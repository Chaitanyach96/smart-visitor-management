from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('register/', views.register_visitor, name='register'),

    path(
        'verify-otp/<int:visitor_id>/',
        views.verify_otp,
        name='verify_otp'
    ),

    path('scan-visitor/', views.scan_visitor, name='scan_visitor'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('visitors/', views.visitor_list, name='visitor_list'),

    path(
        'export-visitors/',
        views.export_visitors_excel,
        name='export_visitors_excel'
    ),

    path(
        'download-qr/<int:visitor_id>/',
        views.download_visitor_qr,
        name='download_visitor_qr'
    ),
]
