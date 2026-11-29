from django.core.management.base import BaseCommand
from core.agenda import expire_requests
class Command(BaseCommand):
    help='Libera propuestas vencidas sin borrar solicitudes ni historial.'
    def handle(self,*args,**options):
        expire_requests()
        from core.calendar_api import expiration
        expiration()
