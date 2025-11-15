from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [
    # Auth & Dashboard
    path('', views.login_view, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),

    # Purchase
    path('purchase/', views.purchase_entry, name='purchase'),
    path('purchase/history/', views.purchase_history, name='purchase_history'),
    path('purchase/edit/<int:id>/', views.edit_purchase, name='edit_purchase'),
    path('purchase/delete/<int:id>/', views.delete_purchase, name='delete_purchase'),
    path('purchase/export/', views.export_purchase_excel, name='export_purchase_excel'),
    path('purchase/export/view/', views.export_excel_view, name='export_excel_view'),
    path('get-last-purchase/', views.get_last_purchase, name='get_last_purchase'),
    path('purchase/new/', views.new_purchase, name='new_purchase'),
path('purchase/', views.purchase_list, name='purchase_list'),
    path('purchase/invoice/<int:pk>/', views.invoice_print, name='invoice_print'),
    path('stock-report/', views.stock_report, name='stock_report'),


    path('add-material/', views.add_material, name='add_material'),
  path('material-list/', views.material_list, name='material_list'),
    path('edit-material/<int:pk>/', views.edit_material, name='edit_material'),
    path('delete-material/<int:pk>/', views.delete_material, name='delete_material'),

    # Sale
    path('sale/', views.sale_entry, name='sale'),
    path('sale/edit/<int:id>/', views.edit_sale, name='edit_sale'),
    path('sale/delete/<int:id>/', views.delete_sale, name='delete_sale'),
    path('sale/export/', views.export_sale_excel, name='export_sale_excel'),
path('get-last-sale/', views.get_last_sale, name='get_last_sale'),
    path('new-sale/', views.new_sale_entry, name='new_sale_entry'),  # 👈 Add this

    # Combined Records (Purchase + Sale)

    # Other exports
    path('export_excel/', views.export_excel, name='export_excel'),



path('records/', views.records, name='records'),
path('sale/history/', views.sale_history, name='sale_history'),
    path('combined-side-export/', views.export_combined_excel, name='combined_side_export'),
    path('purchase-sale-record/', views.purchase_sale_record, name='purchase_sale_record'),
path('sale_detail/<int:id>/', views.sale_detail, name='sale_detail'),
path('sale-invoice/<int:id>/', views.sale_invoice_print, name='sale_invoice_print'),
    path('get-next-receipt/', views.get_next_receipt_no, name='get_next_receipt'),
path('get-available-stock/', views.get_available_stock, name='get_available_stock'),

path('sale/update-distance/<int:sale_id>/', views.update_distance, name='update_distance'),

]



