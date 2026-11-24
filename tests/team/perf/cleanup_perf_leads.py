"""Count / delete the load-test leads (e-mail ``perf.*@example.com`` or
``recov.*@example.com``) in the team org of the ISOLATED area3b stack.

    docker compose -p area3b -f tests/team/perf/docker-compose.area3b.yml \
        exec -T backend python manage.py shell < tests/team/perf/cleanup_perf_leads.py

Prints one line ``AREA3B_DB_STATE {...}`` with the counts before and after, so
every run records the same starting data. Only our own synthetic rows are
deleted; the seed (3 leads, users, org) is left as it is.
"""

import json

from django.db import connection, transaction

from common.models import Org
from leads.models import Lead

ORG_NAME = "SQE Team Org"
PREFIXES = ("perf.", "recov.")


def _set_rls(org_id):
    if connection.vendor == "postgresql":
        with connection.cursor() as cur:
            cur.execute("SELECT set_config('app.current_org', %s, false)", [str(org_id)])


_org = Org.objects.get(name=ORG_NAME)
_set_rls(_org.id)
_ours = Lead.objects.filter(org=_org)
_q = None
for _p in PREFIXES:
    _f = _ours.filter(email__istartswith=_p)
    _q = _f if _q is None else _q | _f
_state = {
    "org": _org.name,
    "leads_total_before": _ours.count(),
    "area3b_leads_before": _q.count(),
}
with transaction.atomic():
    _deleted = _q.delete()[0]
_state.update(
    {
        "rows_deleted_incl_cascade": _deleted,
        "leads_total_after": Lead.objects.filter(org=_org).count(),
        "area3b_leads_after": Lead.objects.filter(org=_org, email__istartswith="perf.").count()
        + Lead.objects.filter(org=_org, email__istartswith="recov.").count(),
    }
)
print("AREA3B_DB_STATE " + json.dumps(_state))
