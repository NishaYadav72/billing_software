from django.db import models
from decimal import Decimal

# 📦 Material Table
class Material(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


# 🔽 Dropdown Models
class DriverList(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class GadiList(models.Model):
    number = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.number


class PurchaseByList(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class PhoneList(models.Model):
    number = models.CharField(max_length=15, unique=True)

    def __str__(self):
        return self.number


class ReceiptList(models.Model):
    number = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.number


# 🧾 Purchase Model

from django.db import models

class Purchase(models.Model):
    date = models.DateField()
    driver = models.CharField(max_length=100)
    gadi_no = models.CharField(max_length=50)
    purchase_by = models.CharField(max_length=100)
    phone_no = models.CharField(max_length=15)

    material = models.ForeignKey('Material', on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=10, decimal_places=2)

    unit_type = models.CharField(
        max_length=10,
        choices=[('ton', 'Ton'), ('cft', 'CFT')],
        default='ton'
    )

    payment_type = models.CharField(
        max_length=20,
        choices=[
            ('cash', 'Cash'),
            ('upi', 'UPI'),
            ('bank', 'Bank Transfer'),
            ('cheque', 'Cheque')
        ],
        default='cash'
    )

    # ✅ New Fields for Royalty
    royalty_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    royalty_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        from .models import StockReport

        # 🔢 Total amount update
        self.total_amount = self.quantity * self.rate

        # ✅ Royalty Calculation
        self.royalty_amount = (self.total_amount * self.royalty_percent) / 100

        # 🔁 Existing record check
        is_new = self.pk is None
        old_obj = None
        if not is_new:
            try:
                old_obj = Purchase.objects.get(pk=self.pk)
            except Purchase.DoesNotExist:
                old_obj = None

        # ✅ Save purchase
        super().save(*args, **kwargs)

        if is_new:
            # 🆕 New purchase → Create stock record
            StockReport.objects.create(
                date=self.date,
                driver=self.driver,
                gadi_no=self.gadi_no,
                purchase_by=self.purchase_by,
                phone_no=self.phone_no,
                material=self.material,
                quantity=self.quantity,
                rate=self.rate,
                unit_type=self.unit_type,
            )
        else:
            # ✏️ Update → delete old record and create new
            if old_obj:
                StockReport.objects.filter(
                    date=old_obj.date,
                    driver=old_obj.driver,
                    gadi_no=old_obj.gadi_no,
                    purchase_by=old_obj.purchase_by,
                    phone_no=old_obj.phone_no,
                    material=old_obj.material,
                    quantity=old_obj.quantity,
                    rate=old_obj.rate,
                    unit_type=old_obj.unit_type,
                ).delete()

            StockReport.objects.create(
                date=self.date,
                driver=self.driver,
                gadi_no=self.gadi_no,
                purchase_by=self.purchase_by,
                phone_no=self.phone_no,
                material=self.material,
                quantity=self.quantity,
                rate=self.rate,
                unit_type=self.unit_type,
            )

    def delete(self, *args, **kwargs):
        from .models import StockReport
        StockReport.objects.filter(
            date=self.date,
            driver=self.driver,
            gadi_no=self.gadi_no,
            purchase_by=self.purchase_by,
            phone_no=self.phone_no,
            material=self.material,
            quantity=self.quantity,
            rate=self.rate,
            unit_type=self.unit_type,
        ).delete()
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.material.name} - {self.date}"

# 💰 Sale Model
class Sale(models.Model):
    date = models.DateField(auto_now_add=True)
    receipt_no = models.CharField(max_length=50)

    sale_party = models.CharField(max_length=100)
    sale_phone = models.CharField(max_length=15)
    site = models.CharField(max_length=100)

    driver_name = models.CharField(max_length=100, blank=True, null=True)
    gadi_no = models.CharField(max_length=50, blank=True, null=True)

    material = models.ForeignKey('Material', on_delete=models.SET_NULL, null=True, blank=True)

    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_type = models.CharField(max_length=10, choices=[('ton', 'Ton'), ('cft', 'CFT')], default='ton')

    rate = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    royalty_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    royalty_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    maintenance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tyre_expenses = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    rokad_exp = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fastag_recharge = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    other_expense = models.TextField(blank=True)
    expenses_by_paid = models.CharField(max_length=100)

    purchase_total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    payment_status = models.CharField(
        max_length=10,
        choices=[('Paid', 'Paid'), ('Due', 'Due')],
        default='Paid'
    )

    payment_type = models.CharField(
        max_length=50,
        choices=[
            ('Cash', 'Cash'),
            ('Google Pay', 'Google Pay'),
            ('PhonePe', 'PhonePe'),
            ('Bank Transfer', 'Bank Transfer'),
            ('UPI', 'UPI')
        ],
        default='Cash'
    )

    stolen_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    diesel_party = models.CharField(max_length=100)

    # ✅ New Fields
    diesel_used = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    diesel = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    distance_km = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    mileage = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    diesel_price = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    diesel_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # calculated in JS

    # Optional: Diesel theft check field (boolean)

    def save(self, *args, **kwargs):
    # Total
     self.total_amount = self.quantity * self.rate

    # Royalty
     self.royalty_amount = (self.total_amount * self.royalty_percent) / 100 if self.royalty_percent else 0

    # Net Profit
     self.net_profit = (
        self.total_amount
        - self.royalty_amount
        - self.maintenance_amount
        - self.tyre_expenses
        - self.rokad_exp
        - self.fastag_recharge
        - self.purchase_total_amount
     )

    # Due Amount
     self.due_amount = self.total_amount - self.paid_amount

    # Payment Status
     self.payment_status = 'Paid' if self.due_amount <= 0 else 'Due'

    # ✅ Diesel Theft Logic with float conversion
     if self.distance_km and self.mileage and self.mileage > 0:
        distance = float(self.distance_km)
        mileage = float(self.mileage)
        expected_diesel = distance / mileage
        self.diesel_theft = float(self.diesel) > expected_diesel
     else:
        self.diesel_theft = False

     super().save(*args, **kwargs)

    def __str__(self):
        return f"Sale to {self.sale_party} on {self.date}"


# 📚 Category Model (Optional/for grouping)
class Category(models.Model):
    name = models.CharField(max_length=100)
    material = models.ForeignKey(Material, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.name} ({self.material.name})"



class StockReport(models.Model):
    date = models.DateField()
    driver = models.CharField(max_length=100)
    gadi_no = models.CharField(max_length=50)
    purchase_by = models.CharField(max_length=100)
    phone_no = models.CharField(max_length=15)

    material = models.ForeignKey(Material, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=10, decimal_places=2)

    unit_type = models.CharField(max_length=10)

    @property
    def total(self):
        return self.quantity * self.rate

    @property
    def sold(self):
        from .models import Sale
        sales = Sale.objects.filter(material=self.material)
        total_sold = sum(s.quantity for s in sales)
        return total_sold

    @property
    def stock(self):
        return self.quantity - self.sold

    def __str__(self):
        return f"{self.material.name} - {self.quantity} {self.unit_type}"


