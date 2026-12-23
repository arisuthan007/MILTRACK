# Database design

| Table | Purpose | Main relationships |
|---|---|---|
| roles | Named access roles | users |
| bases | Authorized operating locations | users, purchases, transfers, assignments, expenditures |
| users | Login identity and assigned base | roles, bases, audit_logs |
| equipment_categories | Equipment classification | equipment |
| equipment | Equipment catalogue | category, all stock records |
| purchases | Acquisition events | base, equipment, creator |
| transfers | Inter-base movement header | source base, destination base, equipment, creator |
| assignments | Personnel issue and return history | base, equipment, creator |
| expenditures | Consumed or written-off quantity | base, equipment, creator |
| inventory_transactions | Signed stock ledger | base, equipment, creator |
| audit_logs | Append-only application event history | user, base |

## Ledger convention

Positive ledger quantities increase physical stock. Negative quantities reduce physical stock. `OPENING`, `PURCHASE`, and `TRANSFER_IN` are positive; `TRANSFER_OUT` and `EXPENDITURE` are negative. Assignment records do not create a physical-stock ledger entry. Available quantity is closing physical quantity less active assigned quantity.

The SQLAlchemy models are defined in `backend/app/models.py`; the PostgreSQL DDL is in `database/schema.sql`.
