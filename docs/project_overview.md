# Project overview

MILTRACK is an academic asset inventory and logistics management prototype. It demonstrates stock movement accounting, purchase registration, inter-base transfers, personnel assignments, expenditure tracking, role-based access and transaction auditing.

## Assumptions

- Each non-administrator user is associated with one base.
- The demonstration uses fictional bases and generic non-sensitive equipment.
- Transfers are recorded as completed transactions at creation time.
- Assignments reserve available stock but do not reduce physical stock.
- Expenditure reduces physical stock.

## Limitations

- No formal multi-step approval workflow is included.
- JWT logout is client-side token disposal; a token revocation list is not implemented.
- The included test suite is a starter suite and should be expanded for all business rules.
- No operational military data or real-world deployment is supported or intended.
