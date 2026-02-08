from celery_config import app as celery_app


@celery_app.task(bind=True, max_retries=3)
def generate_and_store_devis_pdf(self, devis_id, *args, **kwargs):
    print("DEVIS ID %s" % devis_id)
