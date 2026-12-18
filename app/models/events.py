"""Keeps teams.budget (the team's balance) in sync with what is inserted:

    Transaction inserted -> budget + amount   (a top-up)
    Log inserted         -> budget - cost     (a request was charged)

The update runs on the flush's own connection, so it is part of the same
database transaction as the insert: a rollback undoes both. "budget = budget
- x" is computed by Postgres in one statement, so two requests of the same
team at the same moment can't overwrite each other.

An already-loaded Team object keeps its old budget in memory until it is
refreshed, so code that needs the current balance should select the column.
"""

from sqlalchemy import event, update

from app.models.log import Log
from app.models.team import Team
from app.models.transaction import Transaction


def _change_budget(connection, team_id, delta) -> None:
    connection.execute(update(Team).where(Team.id == team_id).values(budget=Team.budget + delta))


@event.listens_for(Transaction, "after_insert")
def add_top_up_to_budget(_mapper, connection, transaction: Transaction) -> None:
    if transaction.team_id is not None:
        _change_budget(connection, transaction.team_id, transaction.amount)


@event.listens_for(Log, "after_insert")
def charge_request_to_budget(_mapper, connection, log: Log) -> None:
    # Free requests (e.g. a timeout, cost 0) leave the budget alone.
    if log.team_id is not None and log.cost:
        _change_budget(connection, log.team_id, -log.cost)
