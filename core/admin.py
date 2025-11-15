from django.contrib import admin
from .models import Sale
from .models import Category, Material

admin.site.register(Sale)
admin.site.register(Category)
admin.site.register(Material)