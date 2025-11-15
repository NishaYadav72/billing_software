def generate_unique_receipt_no():
    from .models import Sale
    last_sale = Sale.objects.order_by('-id').first()
    if last_sale and last_sale.receipt_no and last_sale.receipt_no.startswith('SALE-'):
        last_no = int(last_sale.receipt_no.replace('SALE-', ''))
        return f'SALE-{last_no + 1:04d}'
    return 'SALE-0001'
