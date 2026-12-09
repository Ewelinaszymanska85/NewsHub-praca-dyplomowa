from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Article, Notification


@receiver(post_save, sender=Article)
def create_notification_for_submitted_article(sender, instance, created, **kwargs):
    """
    Gdy nowy artykuł zostaje zapisany ze statusem PENDING (czyli
    zgłoszony przez użytkownika, a nie pobrany z RSS jako APPROVED),
    automatycznie tworzymy powiadomienie widoczne dla administratorów.

    Powiadomienie powstaje tylko dla artykułów z autorem (submitted_by).
    Artykuł PENDING bez autora (np. dodany skryptem lub z RSS) nie jest
    zgłoszeniem użytkownika, więc nie ma czego moderować.

    Warunek `created` gwarantuje, że powiadomienie powstaje tylko
    przy PIERWSZYM zapisie artykułu (nie przy każdej późniejszej
    aktualizacji, np. zmianie statusu przez admina).
    """
    if created and instance.status == "PENDING" and instance.submitted_by_id:
        Notification.objects.create(
            article=instance,
            message=f"Nowe zgłoszenie artykułu: '{instance.title}' oczekuje na moderację.",
        )