from django.core.management.base import BaseCommand
from assets.models import ToxicMessage, ToxicSettings


class Command(BaseCommand):
    help = 'Seed default toxic messages if table is empty'

    def handle(self, *args, **options):
        ToxicSettings.objects.get_or_create(pk=1)

        if ToxicMessage.objects.exists():
            self.stdout.write('Toxic messages already seeded.')
            return

        tab_leave = [
            "WHERE DO YOU THINK YOU'RE GOING?! Get back to work!!!",
            "Nice try sneaking away. Back to the assignment. NOW.",
            "Every time you leave, a senior dev loses their patience.",
        ]
        late_submit = [
            "LATE AGAIN? Seriously?! This is getting embarrassing.",
            "Deadlines exist for a reason. Do better.",
            "Your future employer is already disappointed in you.",
        ]

        for text in tab_leave:
            ToxicMessage.objects.create(trigger='tab_leave', text=text)
        for text in late_submit:
            ToxicMessage.objects.create(trigger='late_submit', text=text)

        self.stdout.write(self.style.SUCCESS(f'Created {len(tab_leave) + len(late_submit)} toxic messages.'))
