from django.db import models


class KnowledgeBase(models.Model):
    id = models.AutoField(primary_key=True)
    question = models.TextField()
    answer = models.TextField()
    category = models.TextField()

    class Meta:
        managed = False
        db_table = "knowledge_base"


class ProductCategory(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.TextField()
    description = models.TextField()
    size_range = models.TextField()
    price_range = models.TextField()

    class Meta:
        managed = False
        db_table = "product_categories"


class StaffMember(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.TextField()
    role = models.TextField()
    specialty = models.TextField()
    schedule = models.TextField()
    contact = models.TextField()

    class Meta:
        managed = False
        db_table = "staff_members"


class ConsultationRecord(models.Model):
    id = models.AutoField(primary_key=True)
    user_id = models.TextField(null=True, blank=True)
    question = models.TextField()
    answer = models.TextField()
    timestamp = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "consultation_records"


class AppConfig(models.Model):
    config_key = models.TextField(primary_key=True)
    config_value = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "app_config"
