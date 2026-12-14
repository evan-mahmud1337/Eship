"""Seed a demo distributor for local development. Idempotent: safe to re-run.

Each slice extends this as its data arrives. Target (CLAUDE.md): one tenant,
2 principals, ~20 products, 10 outlets, 2 routes, 1 SR.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Role, User
from apps.accounts.phone import normalize_bd_phone
from apps.catalog.models import Principal
from apps.tenancy.context import tenant_context
from apps.tenancy.models import Tenant

DEMO_PASSWORD = "demo1234"
COMPANIES = ["আলো ফুডস (Demo)", "নদী কনজিউমার (Demo)"]  # fictional
USERS = [
    ("01700000001", "মালিক (Owner)", Role.OWNER),
    ("01700000002", "এসআর রহিম (SR)", Role.SR),
]


class Command(BaseCommand):
    help = "Create a demo distributor with an owner and one SR."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Allow running with DEBUG off.")

    @transaction.atomic
    def handle(self, *args, force=False, **opts):
        if not settings.DEBUG and not force:
            raise CommandError("Refusing to seed with DEBUG off; pass --force if you really mean it.")
        tenant, _ = Tenant.objects.get_or_create(name="মেসার্স রহমান ট্রেডার্স (Demo)")
        with tenant_context(tenant):
            for phone, name, role in USERS:
                if User.objects.filter(phone=normalize_bd_phone(phone)).exists():
                    continue
                User.objects.create_user(phone, DEMO_PASSWORD, name=name, role=role, tenant=tenant)
            for company in COMPANIES:
                Principal.objects.get_or_create(name=company)
        self.stdout.write(self.style.SUCCESS(f"Seeded tenant #{tenant.pk} '{tenant.name}'"))
        for phone, name, role in USERS:
            self.stdout.write(f"  {role:<6} {phone} / {DEMO_PASSWORD}")
        self.stdout.write(f"  Companies: {', '.join(COMPANIES)}")
