# Postmortem: Orders API outage, 14 October

Duration: 47 minutes. Customer impact: checkout failed for all users.

Root cause: a deploy raised the worker count from 8 to 32 without raising the
Postgres connection pool limit. The pool was exhausted, requests queued, and the
load balancer health checks timed out and pulled every node out of rotation.

Fixes: pool size now derives from worker count; health checks no longer touch
the database; an alert fires when pool usage passes 80%.
