# -*- coding: utf-8 -*-

import collections
import decimal
from decimal import Decimal

from InvoiceGenerator.conf import _

import qrcode

__all__ = ['Address', 'Client', 'Provider', 'Creator', 'Item', 'Invoice', 'PaymentInfo']


class UnicodeProperty(object):
    _attrs = ()

    def __setattr__(self, key, value):
        if key in self._attrs:
            value = value
        self.__dict__[key] = value


class Address(UnicodeProperty):
    """
    Abstract address definition

    :param summary: address header line - name of addressee or company name
    :param division: division of the organisation (second line of the address)
    :param address: line of the address with street and house number
    :param city: city or part of the city
    :param zip_code: zip code (PSČ in Czech)
    :param phone:
    :param email:
    :param bank_name:
    :param bank_account: bank account number
    :param bank_code:
    :param note: note that will be written on the invoice
    :param vat_id: value added tax identification number (DIČ in czech)
    :param vat_note: VAT note
    :param ir: Taxpayer identification Number (IČO in czech)
    :param logo_filename: path to the image of logo of the company
    :param country: country
    """
    _attrs = ('summary', 'address', 'city', 'zip_code', 'phone', 'email',
              'bank_name', 'bank_account', 'bank_code', 'note', 'vat_id', 'ir',
              'logo_filename', 'vat_note', 'country', 'division')

    def __init__(
        self, summary, address='', city='', zip_code='', phone='', email='',
        bank_name='', bank_account='', bank_code='', note='', vat_id='', ir='',
        logo_filename='', vat_note='', country='', division='',
    ):
        self.summary = summary
        self.address = address
        self.division = division
        self.city = city
        self.country = country
        self.zip_code = zip_code
        self.phone = phone
        self.email = email
        self.bank_name = bank_name
        self.bank_account = bank_account
        self.bank_code = bank_code
        self.note = note
        self.vat_id = vat_id
        self.vat_note = vat_note
        self.ir = ir
        self.logo_filename = logo_filename

    def bank_account_str(self):
        """ Returns bank account identifier with bank code after slash """
        if self.bank_code:
            return "%s/%s" % (self.bank_account, self.bank_code)
        else:
            return self.bank_account

    def _get_address_lines(self):
        address_line = [self.summary]
        if self.division:
            address_line.append(self.division)
        address_line += [
            self.address,
            u' '.join(filter(None, (self.zip_code, self.city))),
            ]
        if self.country:
            address_line.append(self.country)
        if self.vat_id:
            address_line.append(_(u'Vat in: %s') % self.vat_id)

        if self.ir:
            address_line.append(_(u'IR: %s') % self.ir)

        return address_line

    def _get_contact_lines(self):
        return [
            self.phone,
            self.email,
            ]


class Client(Address):
    """
    Definition of client (recipient of the invoice) address.
    """
    pass


class Provider(Address):
    """
    Definition of prvider (subject, that issued the invoice) address.
    """
    pass


class Creator(UnicodeProperty):
    """
    Definition of creator of the invoice (ussually an accountant).

    :param name: name of the issuer
    :param stamp_filename: path to file with stamp (or subscription)
    """
    _attrs = ('name', 'stamp_filename')

    def __init__(self, name, stamp_filename=''):
        self.name = name
        self.stamp_filename = stamp_filename


class PaymentInfo(UnicodeProperty):
    """
    Definition of payment information for the invoice.

    :param bank_name: name of the bank
    :param bank_address: address of the bank
    :param bank_account: bank account number
    :param bank_code: bank code
    :param iban: International Bank Account Number
    :param swift: SWIFT/BIC code
    :param paytype: textual description of type of payment
    :param variable_symbol: variable symbol associated with the payment
    :param specific_symbol: specific symbol
    :param note: additional payment note
    """
    _attrs = ('bank_name', 'bank_address', 'bank_account', 'bank_code', 
              'iban', 'swift', 'paytype', 'variable_symbol', 'specific_symbol', 'note')

    def __init__(self, bank_name='', bank_address='', bank_account='', bank_code='',
                 iban='', swift='', paytype='', variable_symbol=None, 
                 specific_symbol=None, note=''):
        self.bank_name = bank_name
        self.bank_address = bank_address
        self.bank_account = bank_account
        self.bank_code = bank_code
        self.iban = iban
        self.swift = swift
        self.paytype = paytype
        self.variable_symbol = variable_symbol
        self.specific_symbol = specific_symbol
        self.note = note

    def bank_account_str(self):
        """ Returns bank account identifier with bank code after slash """
        if self.bank_code:
            return "%s/%s" % (self.bank_account, self.bank_code)
        else:
            return self.bank_account

    def get_payment_lines(self):
        """ Returns list of payment information lines for display """
        lines = []
        if self.bank_name:
            lines.append(self.bank_name)
        if self.bank_address:
            lines.append(self.bank_address)
        if self.bank_account:
            lines.append("Account: %s" % self.bank_account_str())
        if self.iban:
            lines.append("IBAN: %s" % self.iban)
        if self.swift:
            lines.append("SWIFT: %s" % self.swift)
        if self.variable_symbol:
            lines.append("Variable symbol: %s" % self.variable_symbol)
        if self.specific_symbol:
            lines.append("Specific symbol: %s" % self.specific_symbol)
        if self.paytype:
            lines.append("Payment type: %s" % self.paytype)
        if self.note:
            lines.append(self.note)
        return lines


class Item(object):
    """
    Item on the invoice.

    :param count: number of items or quantity associated with unit
    :param price: price for unit
    :param unit: unit in which it is measured (pieces, Kg, l)
    :param tax: the tax rate under which the item falls (in percent)
    :param discount: discount on the item (in percent)
    :param discount_fixed: discount on the item as an amount of money for the whole
        line, without tax; cannot be combined with ``discount``
    :param serial_number: serial number(s) of the delivered piece(s), shown on the delivery note
    """

    def __init__(self, count, price, description='', unit='', tax=Decimal(0), discount=Decimal(0), discount_fixed=Decimal(0),
                 serial_number=''):
        self.count = count
        self.price = price
        self._description = description
        self.unit = unit
        self.tax = tax
        self.discount = discount
        self.discount_fixed = discount_fixed
        self.serial_number = serial_number

    @property
    def total_before_discount(self):
        """ Total price for the items without tax and before discount. """
        return self.price * self.count

    @property
    def discount_amount(self):
        """ Amount subtracted from the total by the discount (without tax). """
        if self.discount_fixed:
            return self.discount_fixed
        return self.total_before_discount * self.discount / Decimal(100)

    @property
    def discount_percentage(self):
        """ Discount expressed in percent, also for a fixed discount. """
        if self.discount_fixed:
            if not self.total_before_discount:
                return Decimal(0)
            return self.discount_fixed / self.total_before_discount * Decimal(100)
        return self.discount

    @property
    def total(self):
        """ Total price for the items without tax, after discount. """
        return self.total_before_discount - self.discount_amount

    @property
    def total_tax(self):
        """ Total price for the items with tax, after discount. """
        return self.total * (Decimal(1) + self.tax / Decimal(100))

    def count_tax(self):
        """ Value of only tax that will be payed for the items. """
        return self.total_tax - self.total

    @property
    def description(self):
        """ Short description of the item. """
        return self._description

    @description.setter
    def description(self, value):
        self._description = value

    @property
    def count(self):
        """ Count or amount of the items. """
        return self._count

    @count.setter
    def count(self, value):
        self._count = Decimal(value)

    @property
    def price(self):
        """ Price for unit. """
        return self._price

    @price.setter
    def price(self, value):
        self._price = Decimal(value)

    @property
    def unit(self):
        """ Unit. """
        return self._unit

    @unit.setter
    def unit(self, value):
        self._unit = value

    @property
    def tax(self):
        """ Tax rate. """
        return self._tax

    @tax.setter
    def tax(self, value):
        if value is None:
            self._tax = Decimal(0)
        else:
            self._tax = Decimal(value)

    @property
    def discount(self):
        """ Discount rate (in percent). """
        return self._discount

    @discount.setter
    def discount(self, value):
        if value is None:
            self._discount = Decimal(0)
        else:
            value = Decimal(value)
            if not Decimal(0) <= value <= Decimal(100):
                raise ValueError("Discount must be between 0 and 100 percent, got %s" % value)
            if value and getattr(self, '_discount_fixed', None):
                raise ValueError("Item can have either a percentage or a fixed discount, not both")
            self._discount = value

    @property
    def discount_fixed(self):
        """ Fixed discount for the whole line (amount of money, without tax). """
        return self._discount_fixed

    @discount_fixed.setter
    def discount_fixed(self, value):
        if value is None:
            self._discount_fixed = Decimal(0)
        else:
            value = Decimal(value)
            if value < 0:
                raise ValueError("Fixed discount must not be negative, got %s" % value)
            if value > self.total_before_discount:
                raise ValueError("Fixed discount %s exceeds the item total %s" % (value, self.total_before_discount))
            if value and self.discount:
                raise ValueError("Item can have either a percentage or a fixed discount, not both")
            self._discount_fixed = value


class Invoice(UnicodeProperty):
    """
    Invoice definition

    :param client: client of the invoice
    :type client: Client
    :param creator: creator of the invoice
    :type creator: Creator
    :param provider: provider of the invoice
    :type provider: Provider
    :param payment_info: payment information for the invoice
    :type payment_info: PaymentInfo
    """
    #: title on the invoice
    title = ""
    #: variable symbol associated with the payment
    variable_symbol = None
    #: specific_symbol
    specific_symbol = None
    #: textual description of type of payment
    paytype = None
    #: number or string used as the invoice identifier
    number = None
    #: iban
    iban = None
    #: swift
    swift = None
    #: payment information object
    payment_info = None
    #: date of exposure
    date = None
    #: due date
    payback = None
    #:  taxable date
    taxable_date = None
    #: currency_locale: locale according to which will be the written currency representations
    currency_locale = "cs_CZ.UTF-8"
    #: currency identifier (e.g. "$" or "Kč")
    currency = u"Kč"

    use_tax = False

    #: round result to integers?
    rounding_result = False

    #: Result rounding strategy (identifiers from `decimal` module).
    #: Default strategy for rounding in Python is bankers' rounding,
    #: which means that half of the X.5 numbers are rounded down and half up.
    #: Use this parameter to set different rounding strategy.
    rounding_strategy = decimal.ROUND_HALF_EVEN

    def __init__(self, client, provider, creator):
        assert isinstance(client, Client)
        assert isinstance(provider, Provider)
        assert isinstance(creator, Creator)

        self.client = client
        self.provider = provider
        self.creator = creator
        self._items = []

        for attr in self._attrs:
            self.__setattr__(attr, '')

    def _price_tax_unrounded(self):
        return sum(item.total_tax for item in self.items)

    @property
    def price(self):
        """ Total sum price without taxes. """
        return self._round_result(sum(item.total for item in self.items))

    @property
    def price_tax(self):
        """ Total sum price including taxes. """
        return self._round_result(self._price_tax_unrounded())

    def add_item(self, item):
        """
        Add item to the invoice.

        :param item: the new item
        :type item: Item class
        """
        assert isinstance(item, Item)
        self._items.append(item)

    def set_payment_info(self, payment_info):
        """
        Set payment information for the invoice.

        :param payment_info: payment information
        :type payment_info: PaymentInfo class
        """
        assert isinstance(payment_info, PaymentInfo)
        self.payment_info = payment_info
        # Synchronize with existing invoice attributes for backward compatibility
        self.iban = payment_info.iban
        self.swift = payment_info.swift
        self.paytype = payment_info.paytype
        self.variable_symbol = payment_info.variable_symbol
        self.specific_symbol = payment_info.specific_symbol

    @property
    def items(self):
        """ Items on the invoice. """
        return self._items

    def _round_price(self, price):
        return decimal.Decimal(price).quantize(0, rounding=self.rounding_strategy)

    @property
    def difference_in_rounding(self):
        """ Difference between rounded price and real price. """
        price = self._price_tax_unrounded()
        return Decimal(self._round_price(price)) - price

    def _get_grouped_items_by_tax(self):
        table = collections.OrderedDict()
        for item in self.items:
            if item.tax not in table:
                table[item.tax] = {'total': item.total, 'total_tax': item.total_tax, 'tax': item.count_tax()}
            else:
                table[item.tax]['total'] += item.total
                table[item.tax]['total_tax'] += item.total_tax
                table[item.tax]['tax'] += item.count_tax()

        return table

    def _round_result(self, price):
        if self.rounding_result:
            return self._round_price(price)
        return price

    def generate_breakdown_vat(self):
        return self._get_grouped_items_by_tax()

    def generate_breakdown_vat_table(self):
        rows = []
        for vat, items in self.generate_breakdown_vat().items():
            rows.append((vat, items['total'], items['total_tax'], items['tax']))

        return rows


class Correction(Invoice):
    """
    Correcting invoice
    """
    _attrs = ('number', 'reason', 'title', 'variable_symbol', 'specific_symbol', 'paytype',
              'date', 'payback', 'taxable_date')

    def __init__(self, client, provider, creator):
        super(Correction, self).__init__(client, provider, creator)


class _EpcPayload(object):
    """ Minimal wrapper with the same interface as QRPlatbaGenerator. """

    def __init__(self, text):
        self.text = text

    def get_text(self):
        return self.text


class QrCodeBuilder(object):
    """
    Builds payment QR code for the invoice.

    * CZK: Czech QR Platba (SPAYD)
    * EUR: EPC QR code (SEPA Credit Transfer, EPC069-12)
    """

    def __init__(self, invoice):
        """
        :param invoice: Invoice
        """
        self.invoice = invoice
        self.qr = None
        self.qr_type = None
        if invoice.currency in ['Kč', 'CZK']:
            self.qr = self._fill(invoice)
            self.qr_type = 'spayd'
        elif invoice.currency in ['€', 'EUR']:
            self.qr = self._fill_epc(invoice)
            if self.qr is not None:
                self.qr_type = 'epc'
        self.tmp_file = None

    def _fill(self, invoice):
        from qrplatba import QRPlatbaGenerator

        qr_kwargs = {
            'account': invoice.provider.bank_account_str(),
            'amount': invoice.use_tax and invoice.price_tax or invoice.price,
            'x_ss': invoice.specific_symbol,
            'currency': 'EUR' if invoice.currency == '€' else invoice.currency,
        }

        if invoice.variable_symbol:
            qr_kwargs['x_vs'] = invoice.variable_symbol

        try:
            qr_kwargs['due_date'] = invoice.payback.strftime("%Y%m%d")
        except AttributeError:
            pass

        qr_kwargs = {k: v for k, v in qr_kwargs.items() if v}

        return QRPlatbaGenerator(**qr_kwargs)

    def _fill_epc(self, invoice):
        """
        EPC QR code payload (EPC069-12, version 002, UTF-8).
        Returns None when IBAN is missing.
        """
        payment_info = getattr(invoice, 'payment_info', None)
        iban = (payment_info.iban if payment_info else None) or invoice.iban
        if not iban:
            return None
        bic = (payment_info.swift if payment_info else None) or invoice.swift or ''

        amount = invoice.use_tax and invoice.price_tax or invoice.price
        amount = Decimal(amount).quantize(Decimal('0.01'))

        reference = invoice.number or ''
        if invoice.variable_symbol:
            reference = ('%s VS %s' % (reference, invoice.variable_symbol)).strip()

        lines = [
            'BCD',                                   # service tag
            '002',                                   # version
            '1',                                     # character set: UTF-8
            'SCT',                                   # SEPA Credit Transfer
            bic.replace(' ', ''),                    # BIC
            (invoice.provider.summary or '')[:70],   # beneficiary name
            iban.replace(' ', ''),                   # beneficiary IBAN
            'EUR%s' % amount,                        # amount
            '',                                      # purpose
            '',                                      # structured reference
            reference[:140],                         # unstructured remittance
        ]
        return _EpcPayload('\n'.join(lines))

    def is_available(self):
        """
        Check if QR code is available (CZK: QR Platba, EUR: EPC QR code)
        """
        return self.qr is not None

    @property
    def filename(self):
        if self.qr is None:
            return None
            
        from tempfile import NamedTemporaryFile
        img = qrcode.make(self.qr.get_text())

        self.tmp_file = NamedTemporaryFile(
            mode='w+b',
            suffix='.png',
            delete=False,
        )
        img.save(self.tmp_file)
        self.tmp_file.close()
        return self.tmp_file.name

    def destroy(self):
        if hasattr(self.tmp_file, 'name'):
            import os
            os.unlink(self.tmp_file.name)
