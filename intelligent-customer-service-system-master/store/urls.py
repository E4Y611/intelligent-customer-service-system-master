from django.urls import path

from . import views

urlpatterns = [
    path("", views.chat_page, name="chat"),
    path("chat/", views.chat_page, name="chat"),
    path("chat/clear/", views.chat_clear, name="chat_clear"),
    path("products/", views.product_page, name="products"),
    path("staff/", views.staff_page, name="staff"),
    path("knowledge/", views.knowledge_page, name="knowledge"),
    path("records/", views.records_page, name="records"),
    path("records/delete/<int:pk>/", views.records_delete, name="records_delete"),
    path("records/clear/", views.records_clear, name="records_clear"),
    path("settings/", views.settings_page, name="settings"),
    path("knowledge/save/", views.knowledge_save, name="knowledge_save"),
    path("knowledge/delete/<int:pk>/", views.knowledge_delete, name="knowledge_delete"),
    path("products/save/", views.product_save, name="product_save"),
    path("products/delete/<int:pk>/", views.product_delete, name="product_delete"),
    path("staff/save/", views.staff_save, name="staff_save"),
    path("staff/delete/<int:pk>/", views.staff_delete, name="staff_delete"),
]
