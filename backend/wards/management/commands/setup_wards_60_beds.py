from django.core.management.base import BaseCommand

from wards.services import WardSetupService


class Command(BaseCommand):
    help = "Idempotently sets up the initial 5 wards and 60 unique physical beds."

    def handle(self, *args, **options):
        result = WardSetupService.ensure_60_beds()
        self.stdout.write(
            self.style.SUCCESS(
                f"Ward & 60-bed setup complete: +{result['created_wards']} ward(s), +{result['created_beds']} bed(s). "
                f"Configured 5-ward total = {result['standard_beds_total']} | Database total = {result['all_beds_total']}"
            )
        )
        for row in result["wards"]:
            self.stdout.write(f"  - {row['name']} ({row['code']}): {row['actual']} beds (target {row['target']})")

