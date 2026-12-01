#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Test skript pro ověření úzkého řádkování v popisu produktu
"""

import os
from InvoiceGenerator.api import Invoice, Item, Client, Provider, Creator, PaymentInfo

# Nastavení jazyka
os.environ["INVOICE_LANG"] = "en"

# Vytvoření základních objektů
client = Client('Roman Dvořák', 
            address='Jahodová 2888/40',
            city='Praha 10',
            zip_code='10600',
            country='Czech Republic')

provider = Provider(
            'Roman Dvořák',
            address='Neplachova 11',
            city='České Budějovice',
            zip_code='37004',
            country='Czech Republic',
            email="romandvorak@astrometers.eu",
            vat_note="Not VAT payer",
            ir="12345678")

creator = Creator('Roman Dvořák')

# Platební informace
payment_info = PaymentInfo(
    bank_name='Air Bank a.s.',
    bank_address='Evropská 2690/17, Praha 6, 16000, Czechia',
    bank_account='3431844014',
    bank_code='3030',
    iban='CZ5830300000003431844014',
    swift='AIRACZPP',
    paytype='Lectronz online payment',
    variable_symbol='250701',
)

# Vytvoření faktury
invoice = Invoice(client, provider, creator)
invoice.currency_locale = 'en_US.UTF-8'
invoice.currency = '€'
invoice.number = 'TEST-TIGHT-LINES'
invoice.use_tax = False
invoice.set_payment_info(payment_info)

# Přidání položky s více řádky pro test úzkého řádkování
invoice.add_item(
    Item(count=1, price=42.2, unit='pcs',
         description="AMUSBMOUNT01: Telescope mount computer interface\n\tWithout USB-cable\n\tWithout ethernet cable\n\tWith mounting screws\n\tIncluding documentation\n\tWarranty: 24 months",
         tax=21))

# Přidání další položky pro srovnání
invoice.add_item(
    Item(count=2, price=25.0, unit='pcs',
         description="USB Cable Type-A to Type-B\n\tLength: 1.5m\n\tUSB 2.0 compatible\n\tHigh quality shielding",
         tax=21))

# Generování PDF
from InvoiceGenerator.pdf import SimpleInvoice

pdf = SimpleInvoice(invoice)
pdf.gen("test_tight_lines.pdf", generate_qr_code=True)

print("Test faktura s úzkým řádkováním byla vygenerována do: test_tight_lines.pdf")
print("\nPopis obsahuje více řádků s úzkým řádkováním (leading=8 pro fontSize=7)")
print("Normální leading by bylo ~8.4, takže toto je mírně úžeji stlačené.")
