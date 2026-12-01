#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Ukázkový skript demonstrující použití nové třídy PaymentInfo
pro InvoiceGenerator.
"""

import os
from InvoiceGenerator.api import Invoice, Item, Client, Provider, Creator, PaymentInfo

# Nastavení jazyka
os.environ["INVOICE_LANG"] = "en"

# Vytvoření klienta
client = Client('Roman Dvořák', 
            address='Jahodová 2888/40',
            city='Praha 10',
            zip_code='10600',
            country='Czech Republic')

# Vytvoření poskytovatele (bez bankovních údajů - ty budou v PaymentInfo)
provider = Provider(
            'Roman Dvořák',
            address='Neplachova 11',
            city='České Budějovice',
            zip_code='37004',
            country='Czech Republic',
            email="romandvorak@astrometers.eu",
            vat_note="Not VAT payer",
            ir="12345678",
            note="\nnot VAT payer\nRegistered in the Trade Register: Municipality Authority of České Budějovice",
            logo_filename="/home/roman/repos/astrometers/logo/logo_dark_500.png")

# Vytvoření vytvoře faktury
creator = Creator('Roman Dvořák')

# NOVÁ FUNKCIONALITA: Vytvoření objektu s platebními informacemi
payment_info = PaymentInfo(
    bank_name='Air Bank a.s.',
    bank_address='Želetavská 1525/1, 140 92 Praha 4, Czech Republic',
    bank_account='3431844014',
    bank_code='3030',
    iban='CZ5830300000003431844014',
    swift='AIRACZPP',
    paytype='Lectronz online payment',
    variable_symbol='250701',
    specific_symbol='001',
    note='Platba za teleskopové příslušenství - uhradit do 14 dnů'
)

# Vytvoření faktury
invoice = Invoice(client, provider, creator)
invoice.currency_locale = 'en_US.UTF-8'
invoice.currency = '€'
invoice.number = 'AM-L-250701'
invoice.use_tax = False

# Nastavení platebních informací pomocí nového objektu
invoice.set_payment_info(payment_info)

# Přidání položky
invoice.add_item(
    Item(count=1, price=42.2, unit='pcs',
         description="AMUSBMOUNT01: Telescope mount computer interface,\nWithout USB-cable,\nWithout ethernet cable",
         tax=21))

# Ukázka použití metod PaymentInfo objektu
print("=== Ukázka PaymentInfo objektu ===")
print(f"Číslo účtu s kódem banky: {payment_info.bank_account_str()}")
print("\nPlatební informace pro zobrazení:")
for line in payment_info.get_payment_lines():
    print(f"  {line}")

# Ukázka přístupu k platebním informacím přes invoice
print(f"\nIBAN z invoice: {invoice.iban}")
print(f"SWIFT z invoice: {invoice.swift}")
print(f"Typ platby z invoice: {invoice.paytype}")

# Generování PDF
from InvoiceGenerator.pdf import SimpleInvoice

pdf = SimpleInvoice(invoice)
pdf.gen("invoice_with_payment_info.pdf", generate_qr_code=True)

print(f"\nFaktura byla vygenerována do: invoice_with_payment_info.pdf")
