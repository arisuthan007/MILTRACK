# Role-based access control

| Capability | Administrator | Base Commander | Logistics Officer |
|---|---|---|---|
| All-base dashboard and inventory | Yes | No | No |
| Assigned-base dashboard and inventory | Yes | Yes | Yes |
| User management | Yes | No | No |
| Purchases | All bases | Assigned base | Assigned base |
| Transfers | All bases | Assigned base as source | Assigned base as source |
| Assignments | All bases | Assigned base | No |
| Expenditures | All bases | Assigned base | No |
| Audit log | All bases | Assigned base | No |

Authorization is enforced in Flask route decorators and base-scope checks. Frontend navigation visibility is a usability feature and is not treated as a security boundary. The server derives the current user from the JWT identity and applies base restrictions to reads and writes.

This demonstration has no separate approval workflow. A production workflow should add explicit approval states, approval authority, separation of duties and immutable approval records before use.
