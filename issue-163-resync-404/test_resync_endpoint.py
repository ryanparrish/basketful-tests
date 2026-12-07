"""
Investigation test: POST /api/v1/program-pauses/{id}/resync/ returns a bare
404 in production (Liz, Dec 7, 2026, six attempts on pause 15, all 404,
while archive/unarchive/list/active on the same viewset returned 200).

These tests run against the basketful_app codebase on main. They prove what
the endpoint does when the request actually reaches the current code:

1. The resync URL resolves to ProgramPauseViewSet.resync.
2. For an existing in-gate pause (multiplier 3, the "triple" case), a staff
   POST returns 200 and stamps last_resync_at.
3. For an existing out-of-gate pause, the view returns 400 JSON — never a
   bare 404. A bare 404 in production therefore means the request never
   reached this view: the deployed backend's URL table lacks the action.
"""
from datetime import timedelta

import pytest
from django.urls import resolve
from django.utils import timezone
from rest_framework.test import APIClient

from apps.lifeskills.api.views import ProgramPauseViewSet
from apps.lifeskills.models import ProgramPause
from apps.orders.tests.factories import UserFactory


@pytest.fixture
def staff_client():
    user = UserFactory(is_staff=True)
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def make_pause(days_until_start, duration_days):
    start = timezone.now() + timedelta(days=days_until_start)
    end = start + timedelta(days=duration_days)
    return ProgramPause.objects.create(pause_start=start, pause_end=end,
                                       reason='investigation test')


@pytest.mark.django_db
def test_resync_route_resolves():
    match = resolve('/api/v1/program-pauses/1/resync/')
    assert match.func.cls is ProgramPauseViewSet
    assert match.func.actions == {'post': 'resync'}


@pytest.mark.django_db
def test_resync_triple_pause_returns_200(staff_client):
    # Starts inside the 10-14 day gate, lasts 20 days -> multiplier 3.
    pause = make_pause(days_until_start=12, duration_days=20)
    assert pause.multiplier == 3
    assert pause.is_active_gate
    resp = staff_client.post(f'/api/v1/program-pauses/{pause.id}/resync/')
    assert resp.status_code == 200, resp.content
    assert 'updated_count' in resp.data
    pause.refresh_from_db()
    assert pause.last_resync_at is not None


@pytest.mark.django_db
def test_resync_out_of_gate_returns_400_not_404(staff_client):
    # Starts 60 days out -> multiplier 1, not in the gate.
    pause = make_pause(days_until_start=60, duration_days=20)
    assert not pause.is_active_gate
    resp = staff_client.post(f'/api/v1/program-pauses/{pause.id}/resync/')
    assert resp.status_code == 400, resp.content
    assert 'detail' in resp.data
