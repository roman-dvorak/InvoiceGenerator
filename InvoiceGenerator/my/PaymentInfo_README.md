# PaymentInfo třída - Dokumentace

## Přehled

Třída `PaymentInfo` byla přidána do InvoiceGenerator modulu pro centralizované spravování všech platebních informací. Nahrazuje rozptýlené bankovní údaje v různých třídách a poskytuje ucelenou strukturu pro platební data.

## Vlastnosti

### Základní bankovní údaje
- `bank_name` - název banky
- `bank_address` - adresa banky  
- `bank_account` - číslo bankovního účtu
- `bank_code` - kód banky

### Mezinárodní platební údaje
- `iban` - International Bank Account Number
- `swift` - SWIFT/BIC kód

### Platební symboly a typ
- `paytype` - textový popis typu platby
- `variable_symbol` - variabilní symbol pro platbu
- `specific_symbol` - specifický symbol
- `note` - dodatečná poznámka k platbě

## Metody

### `bank_account_str()`
Vrací číslo účtu s kódem banky ve formátu "účet/kód".

### `get_payment_lines()`
Vrací seznam řádků s platebními informacemi formátovaný pro zobrazení.

## Použití

### Základní vytvoření objektu
```python
from InvoiceGenerator.api import PaymentInfo

payment_info = PaymentInfo(
    bank_name='Air Bank a.s.',
    bank_address='Želetavská 1525/1, 140 92 Praha 4',
    bank_account='3431844014',
    bank_code='3030',
    iban='CZ5830300000003431844014',
    swift='AIRACZPP',
    paytype='Lectronz online payment',
    variable_symbol='250701',
    note='Platba za služby'
)
```

### Integrace s fakturou
```python
from InvoiceGenerator.api import Invoice, PaymentInfo

# Vytvoření faktury
invoice = Invoice(client, provider, creator)

# Nastavení platebních informací
invoice.set_payment_info(payment_info)
```

### Přístup k informacím
```python
# Formátovaný účet
account_str = payment_info.bank_account_str()  # "3431844014/3030"

# Seznam platebních informací pro zobrazení
payment_lines = payment_info.get_payment_lines()
for line in payment_lines:
    print(line)
```

## Zpětná kompatibilita

Metoda `set_payment_info()` automaticky synchronizuje platební údaje s existujícími atributy faktury:
- `invoice.iban`
- `invoice.swift` 
- `invoice.paytype`
- `invoice.variable_symbol`
- `invoice.specific_symbol`

Tím je zajištěna kompatibilita se stávajícím kódem a PDF generátory.

## Výhody

1. **Centralizace** - všechny platební údaje na jednom místě
2. **Rozšiřitelnost** - snadné přidání nových platebních údajů
3. **Čistota kódu** - lepší organizace a čitelnost
4. **Kompatibilita** - zachována zpětná kompatibilita
5. **Validace** - možnost přidání validačních metod v budoucnu
