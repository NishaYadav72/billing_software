from django import forms
from .models import Purchase
from .models import Sale, Material
from .models import Category
import datetime

class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        exclude = ['receipt_no']  # ✅ Exclude only receipt_no

        widgets = {
            'material': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'type': 'date'}),
            'payment_type': forms.Select(attrs={'class': 'form-control'})  # ✅ Add this
        }

    def __init__(self, *args, **kwargs):
        super(PurchaseForm, self).__init__(*args, **kwargs)
        self.fields['date'].initial = datetime.date.today()
        
class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        exclude = ['net_profit', 'purchase_total_amount']  # ✅ Excluded fields

        widgets = {
            'payment_status': forms.Select(choices=[('Paid', 'Paid'), ('Due', 'Due')]),
            'other_expense': forms.Textarea(attrs={'rows': 2}),
            'payment_type': forms.Select(choices=[
                ('Cash', 'Cash'),
                ('Google Pay', 'Google Pay'),
                ('PhonePe', 'PhonePe'),
                ('Bank Transfer', 'Bank Transfer'),
                ('UPI', 'UPI'),
            ]),
            'diesel_used': forms.TextInput(attrs={'readonly': 'readonly'}),   # ✅ Added
            'diesel_cost': forms.TextInput(attrs={'readonly': 'readonly'}),   # ✅ Added
        }

    def __init__(self, *args, **kwargs):
        super(SaleForm, self).__init__(*args, **kwargs)

        # ✅ Dynamic dropdown for Material field
        self.fields['material'].queryset = Material.objects.all()
        self.fields['material'].empty_label = "Select Material"

        # ✅ Optional: Add placeholder to payment_type
        self.fields['payment_type'].empty_label = "-- Select Payment Type --"

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter category name'})
        }