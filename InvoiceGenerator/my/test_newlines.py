#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Test skript pro ověření funkčnosti odřádkování v popisu produktu pomocí \n
"""

import os
from InvoiceGenerator.api import Invoice, Item, Client, Provider, Creator, PaymentInfo

# Nastavení jazyka
os.environ["INVOICE_LANG"] = "en"

# Vytvoření základních objektů
client = Client('Test Client', 
            address='Test Address 123',
            city='Test City',
            zip_code='12345',
            country='Test Country')

provider = Provider(
            'Test Provider',
            address='Provider Address 456',
            city='Provider City',
            zip_code='67890',
            country='Provider Country',
            email="test@example.com",
            vat_note="Not VAT payer",
            ir="12345678")

creator = Creator('Test Creator')

# Platební informace
payment_info = PaymentInfo(
    bank_name='Test Bank',
    bank_address='Bank Address 789',
    bank_account='1234567890',
    bank_code='1234',
    iban='CZ1234567890123456789',
    swift='TESTBANK',
    paytype='Test payment',
    variable_symbol='123456',
    note='Test payment note'
)

# Vytvoření faktury
invoice = Invoice(client, provider, creator)
invoice.currency_locale = 'en_US.UTF-8'
invoice.currency = '€'
invoice.number = 'TEST-001'
invoice.use_tax = False
invoice.set_payment_info(payment_info)

# Přidání položky s více řádky v popisu
invoice.add_item(
    Item(count=1, price=100.0, unit='pcs',
         description="Test Product\nFirst line of description\nSecond line of description\nThird line with special characters: áčďéěíňóřšťůúýž\nFourth line with numbers: 123 456 789",
         tax=0))

# Přidání další položky pro test
invoice.add_item(
    Item(count=2, price=50.0, unit='pcs',
         description="Another Product\nShort description\nWith multiple\nlines",
         tax=0))

# Generování PDF
from InvoiceGenerator.pdf import SimpleInvoice

pdf = SimpleInvoice(invoice)
pdf.gen("test_newlines.pdf", generate_qr_code=True)

print("Test faktura s odřádkováním byla vygenerována do: test_newlines.pdf")
print("\nPopis položek obsahuje:")
for i, item in enumerate(invoice.items, 1):
    print(f"Položka {i}:")
    print(f"  Popis: {repr(item.description)}")
    print(f"  Zobrazené řádky:")
    for line in item.description.split('\n'):
        print(f"    - {line}")
    print()
