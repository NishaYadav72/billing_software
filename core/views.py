from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from .models import Purchase
from .forms import PurchaseForm
import openpyxl
from .models import Sale
from .forms import SaleForm
from decimal import Decimal
from openpyxl.styles import Font, PatternFill
from django.db.models import Sum
import datetime
from .models import Category, Material
from .forms import CategoryForm
from django.http import JsonResponse
from .models import Purchase, Material, DriverList, GadiList, PurchaseByList, PhoneList, ReceiptList
from .models import StockReport, Sale
from datetime import datetime
import random
from collections import defaultdict
from django.contrib import messages
from .utils import generate_unique_receipt_no  # ✅ Correct import from your own app
from django.views.decorators.csrf import csrf_exempt

def login_view(request):
    if request.method == 'POST':
        uname = request.POST.get('username')
        pwd = request.POST.get('password')
        user = authenticate(request, username=uname, password=pwd)
        if user is not None and user.is_superuser:
            login(request, user)
            return redirect('dashboard')
        else:
            return render(request, 'login.html', {'error': 'Invalid credentials or not admin'})
    return render(request, 'login.html')






@login_required
def dashboard(request):
    purchases = Purchase.objects.all()
    sales = Sale.objects.all()

    # === Summary ===
    total_purchase_qty = purchases.aggregate(Sum('quantity'))['quantity__sum'] or 0
    total_purchase_amount = sum(p.total_amount for p in purchases)
    total_sale_qty = sales.aggregate(Sum('quantity'))['quantity__sum'] or 0  # ✅ full sale for total summary
    total_sale_amount = sales.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    net_profit = sales.aggregate(Sum('net_profit'))['net_profit__sum'] or 0
    total_paid = sales.aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
    total_due = sales.aggregate(Sum('due_amount'))['due_amount__sum'] or 0
    paid_count = sales.filter(payment_status__iexact='Paid').count()
    due_count = sales.exclude(payment_status__iexact='Paid').count()

    # === Stock Calculation (❗ Genuine Sale Only) ===
    stock_data = defaultdict(lambda: {'purchased': Decimal('0.00'), 'sold': Decimal('0.00'), 'remaining': Decimal('0.00')})

    # ✅ Purchases
    for p in StockReport.objects.all():
        stock_data[p.material.name]['purchased'] += Decimal(p.quantity)

    # ✅ Sales (excluding chori ka maal)
    for s in sales:
        if s.material:
            genuine_qty = Decimal(s.quantity) - Decimal(s.stolen_quantity or 0)
            stock_data[s.material.name]['sold'] += genuine_qty

    # ✅ Remaining = Purchase - (Quantity - Stolen)
    for mat in stock_data:
        purchased = stock_data[mat]['purchased']
        sold = stock_data[mat]['sold']
        stock_data[mat]['remaining'] = purchased - sold

    # === Chart data ===
    chart_labels = list(stock_data.keys())
    chart_remaining_values = [float(stock_data[m]['remaining']) for m in chart_labels]
    total_stock_remaining = sum(chart_remaining_values)

    return render(request, 'dashboard/index.html', {
        'total_purchase_qty': total_purchase_qty,
        'total_purchase_amount': total_purchase_amount,
        'total_sale_qty': total_sale_qty,
        'total_sale_amount': total_sale_amount,
        'net_profit': net_profit,
        'total_paid': total_paid,
        'total_due': total_due,
        'paid_count': paid_count,
        'due_count': due_count,
        'stock_data': dict(stock_data),
        'chart_labels': chart_labels,
        'chart_remaining_values': chart_remaining_values,
        'total_stock_remaining': total_stock_remaining,
    })

def logout_view(request):
    logout(request)
    return redirect('login')

def purchase_entry(request):
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            purchase = form.save(commit=False)

            # ✅ Total amount calculation
            purchase.total_amount = purchase.quantity * purchase.rate

            # ✅ Har baar ek naya record save hoga
            purchase.save()

            return redirect('purchase_history')
    else:
        form = PurchaseForm()

    # ✅ Send data to template
    purchase_list = Purchase.objects.all().order_by('-id')

    # Send dropdown values
    drivers = Purchase.objects.values_list('driver', flat=True).distinct()
    gadi_nos = Purchase.objects.values_list('gadi_no', flat=True).distinct()
    phones = Purchase.objects.values_list('phone_no', flat=True).distinct()
    purchases_by = Purchase.objects.values_list('purchase_by', flat=True).distinct()

    return render(request, 'dashboard/purchase.html', {
        'form': form,
        'purchase_list': purchase_list,
        'drivers': drivers,
        'gadi_nos': gadi_nos,
        'phones': phones,
        'purchases_by': purchases_by,
    })

def new_purchase(request):
    # Auto generate receipt number like: RCPT20250707-1234
    today = datetime.now().strftime('%Y%m%d')
    random_number = random.randint(1000, 9999)
    generated_receipt = f"RCPT{today}-{random_number}"

    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('purchase_history')  # replace with your success URL name
    else:
        form = PurchaseForm()

    return render(request, 'dashboard/new_purchase.html', {'form': form})

def invoice_print(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    return render(request, 'dashboard/invoice_print.html', {'purchase': purchase})


def purchase_list(request):
    form = PurchaseForm()

    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('purchase_list')  # redirect hone ke baad latest data reload hoga

    # IMPORTANT: Get fresh list after POST too
    purchases = Purchase.objects.all().order_by('-id')

    context = {
        'form': form,
        'purchase_list': purchases,
        'drivers': Purchase.objects.values_list('driver', flat=True).distinct(),
        'gadi_nos': Purchase.objects.values_list('gadi_no', flat=True).distinct(),
        'purchases_by': Purchase.objects.values_list('purchase_by', flat=True).distinct(),
        'phones': Purchase.objects.values_list('phone_no', flat=True).distinct(),
        'receipts': Purchase.objects.values_list('receipt_no', flat=True).distinct(),
    }

    return render(request, 'dashboard/purchase.html', context)

def purchase_history(request):
    purchases = Purchase.objects.all()

    purchase_by = request.GET.get('purchase_by')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    if purchase_by:
        purchases = purchases.filter(purchase_by__icontains=purchase_by)

    if start_date and end_date:
        purchases = purchases.filter(date__range=[start_date, end_date])
    elif start_date:
        purchases = purchases.filter(date__gte=start_date)
    elif end_date:
        purchases = purchases.filter(date__lte=end_date)

    return render(request, 'dashboard/purchase_history.html', {
        'purchases': purchases,
        'filter_purchase_by': purchase_by or '',
        'filter_start_date': start_date or '',
        'filter_end_date': end_date or '',
    })

def edit_purchase(request, id):
    purchase = get_object_or_404(Purchase, id=id)
    if request.method == 'POST':
        form = PurchaseForm(request.POST, instance=purchase)
        if form.is_valid():
            form.save()
            return redirect('purchase_history')
    else:
        form = PurchaseForm(instance=purchase)
    return render(request, 'dashboard/edit_purchase.html', {'form': form})

def delete_purchase(request, id):
    purchase = get_object_or_404(Purchase, id=id)
    purchase.delete()
    return redirect('purchase_history')

def export_excel_view(request):
    purchases = Purchase.objects.all().order_by('-id')
    return render(request, 'dashboard/export_excel.html', {'purchases': purchases})

def export_purchase_excel(request):
    purchases = Purchase.objects.all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Purchase Records"

    # Header
    ws.append(['S.No', 'Date', 'Driver', 'Gadi No', 'Purchase By', 'Material', 'Qty', 'Rate', 'Total'])

    for i, p in enumerate(purchases, start=1):
        ws.append([
            i,
            p.date.strftime("%Y-%m-%d"),   # Format date
            p.driver,
            p.gadi_no,
            p.purchase_by,
            p.material.name if p.material else "",  # ✅ FIXED here
            float(p.quantity),
            float(p.rate),
            float(p.total_amount),  # float ensures compatibility
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=PurchaseRecords.xlsx'
    wb.save(response)
    return response

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=PurchaseRecords.xlsx'
    wb.save(response)
    return response

def sale_entry(request):
    latest_purchase = Purchase.objects.last()
    purchase_amount = Decimal(str(latest_purchase.total_amount)) if latest_purchase else Decimal('0.00')

    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            sale.purchase_total_amount = purchase_amount

            # ✅ Available Stock Calculation
            material = sale.material
            total_purchase_qty = Purchase.objects.filter(material=material).aggregate(total=Sum('quantity'))['total'] or 0
            total_sale_qty = Sale.objects.filter(material=material).aggregate(total=Sum('quantity'))['total'] or 0
            total_stolen_qty = Sale.objects.filter(material=material).aggregate(total=Sum('stolen_quantity'))['total'] or 0
            available_stock = float(total_purchase_qty - (total_sale_qty - total_stolen_qty))

            sale_qty = float(sale.quantity)

            # ✅ Chori ka maal logic
            if sale_qty > available_stock:
                sale.stolen_quantity = round(sale_qty - available_stock, 2)
                messages.warning(request, f"⚠️ {sale.stolen_quantity} qty chori ka maal hai.")
            else:
                sale.stolen_quantity = 0

            # ✅ Financial fields
            sale.total_amount = sale.quantity * sale.rate
            sale.net_profit = sale.total_amount - purchase_amount

            # ✅ Extra fields
            sale.driver_name = form.cleaned_data.get('driver_name')
            sale.gadi_no = form.cleaned_data.get('gadi_no')
            sale.diesel_cost = form.cleaned_data.get('diesel_cost')  # ✅ ADD THIS LINE

            # ✅ Diesel Alert Logic (based on gadi_no & distance)
            mileage_map = {
                "BR01AB1234": 4,   # 4 km/litre
                "BR01CD5678": 5,
                "BR02XY9999": 6,
            }

            if sale.gadi_no and sale.distance_km > 0 and sale.diesel > 0:
                mileage = mileage_map.get(sale.gadi_no.strip().upper(), 4)  # default: 4 km/l
                expected_diesel = float(sale.distance_km) / mileage
                if float(sale.diesel) > expected_diesel:
                    diff = float(sale.diesel) - expected_diesel
                    messages.warning(request, f"🚨 Diesel Alert: {sale.gadi_no} used {sale.diesel}L but expected ~{expected_diesel:.2f}L. Possible extra {diff:.2f}L.")

            # ✅ Payment logic
            if sale.paid_amount < sale.total_amount:
                sale.payment_status = "Due"
            else:
                sale.payment_status = "Paid"
                sale.paid_amount = sale.paid_amount or sale.total_amount

            sale.save()
            messages.success(request, "✅ Sale added successfully.")
            return redirect('sale_history')

    else:
        form = SaleForm(initial={'purchase_total_amount': purchase_amount})

    sales = Sale.objects.all().order_by('-id')
    all_parties = Sale.objects.values_list('sale_party', flat=True)
    sale_parties = list(set(all_parties))

    return render(request, 'dashboard/sale.html', {
        'form': form,
        'sales': sales,
        'sale_parties': sale_parties,
    })

def sale_history(request):
    sales = Sale.objects.all().order_by('-date')

    # Get filter values from GET parameters
    status = request.GET.get('status')
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    gadi_no = request.GET.get('gadi_no')

    # Apply status filter
    if status == "Due":
        sales = sales.filter(payment_status='Due')
    elif status == "Paid":
        sales = sales.filter(payment_status='Paid')

    # Apply date range filter
    if from_date:
        sales = sales.filter(date__gte=from_date)
    if to_date:
        sales = sales.filter(date__lte=to_date)

    # Apply Gadi No filter (case-insensitive match)
    if gadi_no:
        sales = sales.filter(gadi_no__icontains=gadi_no)

    context = {
        'sales': sales,
        'selected_status': status,
    }

    return render(request, 'dashboard/sale_history.html', context)
def purchase_sale_record(request):
    purchases = Purchase.objects.all().order_by('-date')
    sales = Sale.objects.all().order_by('-date')
    return render(request, 'dashboard/purchase_sale_report.html', {
        'purchases': purchases,
        'sales': sales
    })
def edit_sale(request, id):
    sale = get_object_or_404(Sale, id=id)
    form = SaleForm(instance=sale)
    if request.method == 'POST':
        form = SaleForm(request.POST, instance=sale)
        if form.is_valid():
            form.save()
        return redirect('sale_history')
    return render(request, 'dashboard/edit_sale.html', {'form': form})

def delete_sale(request, id):
    sale = get_object_or_404(Sale, id=id)
    sale.delete()
    return redirect('sale_history')

def export_sale_excel(request):
    sales = Sale.objects.all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sales Report"

    # ✅ Updated headers with Paid/Due/Status
    headers = [
        'S.No', 'Sale Party', 'Phone', 'Site', 'Receipt No', 'Quantity', 'Rate', 'Total Amount',
        'Paid Amount', 'Due Amount', 'Payment Status',  # ✅ New Columns
        'Maintenance', 'Expenses By', 'Tyre Expenses', 'Rokad Exp', 'Fastag', 'Diesel',
        'Diesel Party', 'Other Expense', 'Net Profit', 'Date'
    ]
    ws.append(headers)

    for i, s in enumerate(sales, start=1):
        ws.append([
            i,
            s.sale_party,
            s.sale_phone,
            s.site,
            s.receipt_no,
            float(s.quantity),  # ✅ Ton/Fit added

            float(s.rate),
            float(s.total_amount),

            float(s.paid_amount),            # ✅ Paid Amount
            float(s.due_amount),             # ✅ Due Amount
            s.payment_status,                # ✅ Status

            float(s.maintenance_amount),
            s.expenses_by_paid,
            float(s.tyre_expenses),
            float(s.rokad_exp),
            float(s.fastag_recharge),
            float(s.diesel),
            s.diesel_party,
            s.other_expense,
            float(s.net_profit),
            str(s.date)
        ])
    filename = f"Sale_Report_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename={filename}'
    wb.save(response)
    return response


@login_required
def records(request):
    return render(request, 'dashboard/purchase_sale_record.html')

def logout_view(request):
    logout(request)
    return redirect('login')

def export_excel(request):
    return HttpResponse("Excel export feature coming soon.")




def export_combined_excel(request):
    import openpyxl
    from django.http import HttpResponse
    from .models import Purchase, Sale

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Combined Records"

    # Purchase headers
    purchase_headers = [
        'S.No', 'Date', 'Driver', 'Gadi No', 'Purchase By', 'Phone',
        'Material', 'Quantity', 'Rate', 'Total Amount'
    ]

    # Sale headers (with added fields at the end)
    sale_headers = [
        'S.No', 'Date', 'Sale Party', 'Phone', 'Site', 'Receipt No', 'Material',
        'Quantity', 'Rate', 'Total Amount', 'Paid Amount', 'Payment Type', 'Due Amount',
        'Payment Status', 'Maintenance', 'Expenses By', 'Tyre', 'Rokad', 'Fastag',
        'Diesel', 'Diesel Party', 'Other Expense',
        'Distance (KM)', 'Diesel Price', 'Mileage', 'Diesel Cost', 'Diesel Used (Litre)', 'Net Profit'
    ]

    # Combined Header
    combined_header = purchase_headers + [''] + sale_headers
    ws.append(combined_header)

    # Fetch data
    purchases = list(Purchase.objects.all())
    sales = list(Sale.objects.all())
    max_rows = max(len(purchases), len(sales))

    for i in range(max_rows):
        row = []

        # Purchase data
        if i < len(purchases):
            p = purchases[i]
            row += [
                i + 1,
                p.date.strftime('%Y-%m-%d') if p.date else '',
                p.driver,
                p.gadi_no,
                p.purchase_by,
                p.phone_no,
                p.material.name if p.material else '',
                float(p.quantity),
                float(p.rate),
                round(float(p.total_amount), 2)
            ]
        else:
            row += [''] * 11

        row.append('')  # spacer

        # Sale data
        if i < len(sales):
            s = sales[i]
            row += [
                i + 1,
                s.date.strftime('%Y-%m-%d') if s.date else '',
                s.sale_party,
                s.sale_phone,
                s.site,
                s.receipt_no,
                s.material.name if s.material else '',
                float(s.quantity),
                float(s.rate),
                float(s.total_amount),
                float(s.paid_amount),
                s.payment_type,
                float(s.due_amount),
                s.payment_status,
                float(s.maintenance_amount),
                s.expenses_by_paid,
                float(s.tyre_expenses),
                float(s.rokad_exp),
                float(s.fastag_recharge),
                float(s.diesel),
                s.diesel_party,
                s.other_expense,
                float(s.distance_km) if s.distance_km else '',
                float(s.diesel_price) if s.diesel_price else '',
                float(s.mileage) if s.mileage else '',
                float(s.diesel_cost) if s.diesel_cost else '',
                float(s.diesel_used) if s.diesel_used else '',
                float(s.net_profit),

            ]
        else:
            row += [''] * 28  # updated to match new columns

        ws.append(row)

    # Optional column width tuning
    ws.column_dimensions['B'].width = 12  # Purchase Date
    ws.column_dimensions['N'].width = 12  # Sale Date

    # Prepare and send response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=Combined_Side_by_Side_Report.xlsx'
    wb.save(response)
    return response

def purchase_sale_report(request):
    purchases = Purchase.objects.all().order_by('-date')
    sales = Sale.objects.all().order_by('-date')
    return render(request, 'dashboard/combined_report.html', {
        'purchases': purchases,
        'sales': sales
    })



@property
def due_amount(self):
    return self.total_amount - self.paid_amount

def due_sales(request):
    sales = Sale.objects.filter(is_credit=True, payment_status='Due')
    return render(request, 'dashboard/due_sales.html', {'sales': sales})


def purchase_sale_record(request):
    purchases = Purchase.objects.all().order_by('-date')
    sales = Sale.objects.all().order_by('-date')
    return render(request, 'dashboard/purchase_sale_report.html', {
        'purchases': purchases,
        'sales': sales
    })

def sale_detail(request, id):
    sale = get_object_or_404(Sale, id=id)
    return render(request, 'dashboard/sale_detail.html', {'sale': sale})



def add_material(request):
    if request.method == 'POST':
        name = request.POST['name']
        if name:  # optional duplicate check
            Material.objects.create(name=name)
            return redirect('add_material')  # redirect to same or any page
    return render(request, 'dashboard/add_material.html')


def material_list(request):
    materials = Material.objects.all()
    return render(request, 'dashboard/material_list.html', {'materials': materials})


def edit_material(request, pk):
    material = get_object_or_404(Material, pk=pk)
    if request.method == 'POST':
        name = request.POST['name']
        material.name = name
        material.save()
        return redirect('material_list')
    return render(request, 'dashboard/edit_material.html', {'material': material})


def delete_material(request, pk):
    material = get_object_or_404(Material, pk=pk)
    material.delete()
    return redirect('material_list')


def manage_purchase(request):
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('manage_purchase')  # reload page after save
    else:
        form = PurchaseForm()

    context = {
        'form': form,
        'purchase_list': Purchase.objects.all(),
        'drivers': Purchase.objects.values_list('driver', flat=True).distinct(),
        'gadi_nos': Purchase.objects.values_list('gadi_no', flat=True).distinct(),
        'phones': Purchase.objects.values_list('phone_no', flat=True).distinct(),
        'purchases_by': Purchase.objects.values_list('purchase_by', flat=True).distinct(),
        'receipts': Purchase.objects.values_list('receipt_no', flat=True).distinct(),
    }
    return render(request, 'dashboard/manage_purchase.html', context)


def get_last_purchase(request):
    party = request.GET.get('party')
    if party:
        last_purchase = Purchase.objects.filter(purchase_by=party).order_by('-id').first()
        if last_purchase:
            return JsonResponse({
                'success': True,
                'driver': last_purchase.driver,
                'gadi_no': last_purchase.gadi_no,
                'phone_no': last_purchase.phone_no,
                'material_id': last_purchase.material.id,              # send ID to select dropdown
                'material_name': last_purchase.material.name,          # optional: material name
                'rate': last_purchase.rate,
                'quantity': last_purchase.quantity,
                'unit_type': last_purchase.unit_type,                  # example: "kgs"
                'amount': last_purchase.total_amount,                  # using @property
            })
    return JsonResponse({'success': False})




def stock_report(request):
    stock_entries = StockReport.objects.all().order_by('id')  # FIFO order

    # ✅ Build sale_map: material_id → actual sold (excluding stolen qty)
    sale_map = defaultdict(Decimal)

    for sale in Sale.objects.all():
        material_id = sale.material.id if sale.material else None
        if material_id:
            actual_sold = Decimal(sale.quantity) - Decimal(sale.stolen_quantity or 0)
            sale_map[material_id] += actual_sold

    report = []

    for entry in stock_entries:
        material_id = entry.material.id
        quantity_decimal = Decimal(str(entry.quantity))
        rate_decimal = Decimal(str(entry.rate))

        sold = Decimal('0')

        # FIFO sale subtraction
        if material_id in sale_map:
            if sale_map[material_id] >= quantity_decimal:
                sold = quantity_decimal
                sale_map[material_id] -= quantity_decimal
            else:
                sold = sale_map[material_id]
                sale_map[material_id] = Decimal('0')

        remaining = quantity_decimal - sold

        if remaining > 0:
            total = quantity_decimal * rate_decimal

            report.append({
                'date': entry.date,
                'driver': entry.driver,
                'gadi_no': entry.gadi_no,
                'purchase_by': entry.purchase_by,
                'phone_no': entry.phone_no,
                'material': entry.material,
                'quantity': entry.quantity,
                'rate': entry.rate,
                'unit_type': entry.unit_type,
                'sold': sold,
                'stock': remaining,
                'total': total,
            })

    return render(request, 'dashboard/stock_report.html', {'report': report})


def get_last_sale(request):
    party_name = request.GET.get('party')
    receipt_no = generate_unique_receipt_no()  # 👈 unique receipt generator function

    if party_name:
        last_sale = Sale.objects.filter(sale_party=party_name).order_by('-id').first()
        if last_sale:
           return JsonResponse({
    'success': True,
    'sale_phone': last_sale.sale_phone or '',
    'site': last_sale.site or '',
    'material_id': last_sale.material.id if last_sale.material else '',
    'unit_type': last_sale.unit_type or '',
    'driver': last_sale.driver_name or '',
    'gadi_no': last_sale.gadi_no or '',
    'receipt_no': receipt_no,  # ✅ unique receipt no
    'payment_type': last_sale.payment_type,
    'diesel': str(last_sale.diesel),
    'diesel_party': last_sale.diesel_party,
})

    # Even if no last sale found, return a new receipt_no
    return JsonResponse({
        'success': False,
        'receipt_no': receipt_no
    })





@login_required
def new_sale_entry(request):
    latest_purchase = Purchase.objects.last()
    purchase_amount = Decimal(str(latest_purchase.total_amount)) if latest_purchase else Decimal('0.00')

    # ✅ Generate next receipt number
    last_sale = Sale.objects.last()
    if last_sale and last_sale.receipt_no:
        try:
            last_number = int(str(last_sale.receipt_no).replace('SALE-', ''))
            next_receipt = f"SALE-{last_number + 1:04d}"
        except ValueError:
            next_receipt = "SALE-0001"
    else:
        next_receipt = "SALE-0001"

    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)

            material = sale.material
            sale_qty = float(sale.quantity)

            # ✅ Stock Calculation
            total_purchase_qty = Purchase.objects.filter(material=material).aggregate(total=Sum('quantity'))['total'] or 0
            total_sale_qty = Sale.objects.filter(material=material).aggregate(total=Sum('quantity'))['total'] or 0
            total_stolen_qty = Sale.objects.filter(material=material).aggregate(total=Sum('stolen_quantity'))['total'] or 0
            available_stock = float(total_purchase_qty - (total_sale_qty - total_stolen_qty))
            if available_stock < 0:
                available_stock = 0

            # ✅ Stolen Quantity Logic
            if sale_qty > available_stock:
                sale.stolen_quantity = round(sale_qty - available_stock, 2)
                messages.warning(request, f"⚠️ {sale.stolen_quantity} qty chori ka maal hai.")
            else:
                sale.stolen_quantity = 0

            # ✅ Receipt + Financials
            sale.receipt_no = next_receipt
            sale.purchase_total_amount = purchase_amount
            sale.total_amount = sale.quantity * sale.rate

            # ✅ Royalty
            sale.royalty_amount = (sale.total_amount * sale.royalty_percent) / 100 if sale.royalty_percent else 0

            # ✅ Diesel Used & Cost Calculation (Backend side)
            if sale.distance_km and sale.mileage and sale.diesel_price:
                try:
                    used = float(sale.distance_km) / float(sale.mileage)
                    cost = used * float(sale.diesel_price)
                    sale.diesel_used = used
                    sale.diesel_cost = cost
                except ZeroDivisionError:
                    sale.diesel_used = 0
                    sale.diesel_cost = 0

            # ✅ Net Profit Calculation
            sale.net_profit = (
                sale.total_amount
                - sale.royalty_amount
                - sale.maintenance_amount
                - sale.tyre_expenses
                - sale.rokad_exp
                - sale.fastag_recharge
                - sale.purchase_total_amount
            )

            # ✅ Payment Info
            sale.due_amount = sale.total_amount - sale.paid_amount
            sale.payment_status = "Due" if sale.due_amount > 0 else "Paid"

            # ✅ Diesel Fraud Alert (optional)
            mileage_map = {
                "BR01AB1234": 4,
                "BR01CD5678": 5,
                "BR02XY9999": 6,
            }
            if sale.gadi_no and sale.distance_km > 0 and sale.diesel > 0:
                mileage = mileage_map.get(sale.gadi_no.strip().upper(), 4)
                expected_diesel = float(sale.distance_km) / mileage
                if float(sale.diesel) > expected_diesel:
                    extra_diesel = float(sale.diesel) - expected_diesel
                    messages.warning(request, f"🚨 Diesel Alert: {sale.gadi_no} used {sale.diesel}L but expected ~{expected_diesel:.2f}L. Extra {extra_diesel:.2f}L possible.")

            sale.save()
            messages.success(request, "✅ Sale added successfully.")
            return redirect('sale_history')
    else:
        form = SaleForm(initial={
            'purchase_total_amount': purchase_amount,
        })

    return render(request, 'dashboard/new_sale.html', {
        'form': form,
        'next_receipt': next_receipt,
        'sale_parties': Sale.objects.values_list('sale_party', flat=True).distinct(),
    })


def sale_invoice_print(request, id):
    sale = get_object_or_404(Sale, id=id)
    return render(request, 'dashboard/sale_invoice.html', {'sale': sale})


def generate_receipt_no():
    today = datetime.date.today().strftime('%Y%m%d')
    last_sale = Sale.objects.filter(receipt_no__startswith=f"RCPT{today}").order_by('-id').first()

    if last_sale and last_sale.receipt_no:
        last_number = int(last_sale.receipt_no.split('-')[-1])
        new_number = last_number + 1
    else:
        new_number = 1001

    return f"RCPT{today}-{new_number}"

def get_next_receipt_no(request):
    last_sale = Sale.objects.last()
    if last_sale and last_sale.receipt_no:
        try:
            last_no = int(str(last_sale.receipt_no).replace('SALE-', ''))
        except:
            last_no = 0
        next_receipt = f"SALE-{last_no + 1:04d}"
    else:
        next_receipt = "SALE-0001"

    return JsonResponse({"next_receipt": next_receipt})



def create_sale(request):
    if request.method == 'POST':
        material = request.POST.get('material')  # assuming it's a string or ID
        quantity = float(request.POST.get('quantity'))

        # ✅ Calculate total available stock
        total_purchase_qty = Purchase.objects.filter(material_id=material).aggregate(total=models.Sum('quantity'))['total'] or 0
        total_sale_qty = Sale.objects.filter(material_id=material).aggregate(total=models.Sum('quantity'))['total'] or 0

        available_qty = total_purchase_qty - total_sale_qty

        if quantity > available_qty:
            messages.error(request, f'This product has only {available_qty} quantity available.')
            return redirect('new_sale_entry')  # your form page

        # ✅ Proceed with saving the sale
        # Example:
        Sale.objects.create(
            material_id=material,
            quantity=quantity,
            rate=request.POST.get('rate'),
            total_amount=request.POST.get('total_amount'),
            # other fields...
        )
        messages.success(request, 'Sale entry added successfully.')
        return redirect('sale_list')

    # If GET request
    return render(request, 'dashboard/new_sale.html')

# views.py
from decimal import Decimal
from django.db.models import Sum, F, DecimalField, ExpressionWrapper

def get_available_stock(request):
    material_id = request.GET.get('material_id')
    if material_id:
        try:
            material = Material.objects.get(id=material_id)
        except Material.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Material not found'})

        total_purchase = Purchase.objects.filter(material=material).aggregate(
            total=Sum('quantity'))['total'] or Decimal('0.00')

        total_sale = Sale.objects.filter(material=material).aggregate(
            total=Sum('quantity'))['total'] or Decimal('0.00')

        total_stolen = Sale.objects.filter(material=material).aggregate(
            total=Sum('stolen_quantity'))['total'] or Decimal('0.00')

        # ✅ Subtract only actual sold from store
        actual_sold_from_stock = total_sale - total_stolen

        available_stock = total_purchase - actual_sold_from_stock

        if available_stock < 0:
            available_stock = Decimal('0.00')

        return JsonResponse({
            'success': True,
            'available_stock': float(round(available_stock, 2)),
            'material': material.name,
            'purchased': float(total_purchase),
            'sold': float(total_sale),
            'stolen': float(total_stolen),
        })

    return JsonResponse({'success': False, 'message': 'Material ID not provided'})





from decimal import Decimal

def update_distance(request, sale_id):
    sale = get_object_or_404(Sale, id=sale_id)
    if request.method == 'POST':
        distance = request.POST.get('distance_km')
        if distance:
            sale.distance_km = float(distance)

            # ✅ Safely calculate diesel_used and diesel_cost
            if sale.mileage and sale.diesel_price:
                mileage = float(sale.mileage)
                price = float(sale.diesel_price)
                diesel_used = float(distance) / mileage
                diesel_cost = diesel_used * price

                sale.diesel_used = round(diesel_used, 2)
                sale.diesel_cost = round(diesel_cost, 2)

            sale.save()
    return redirect('sale_history')
