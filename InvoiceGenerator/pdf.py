# -*- coding: utf-8 -*-
import errno
import locale
import os
import warnings

from InvoiceGenerator.api import Invoice, QrCodeBuilder
from InvoiceGenerator.conf import FONT_BOLD_PATH, FONT_PATH
from InvoiceGenerator.conf import LANGUAGE, get_gettext

from PIL import Image

from babel.dates import format_date
from babel.numbers import format_currency

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Frame, KeepInFrame, Paragraph


__all__ = ['SimpleInvoice', 'ProformaInvoice', 'CorrectingInvoice', 'DeliveryNote']


def get_lang():
    return os.environ.get("INVOICE_LANG", LANGUAGE)


def _(*args, **kwargs):
    lang = get_lang()
    try:
        gettext = get_gettext(lang)
    except ImportError:
        def gettext(x): x
    except OSError as e:
        if e.errno == errno.ENOENT:
            def gettext(x): x
        else:
            raise
    return gettext(*args, **kwargs)


class BaseInvoice(object):

    def __init__(self, invoice):
        assert isinstance(invoice, Invoice), "invoice is not instance of Invoice"

        self.invoice = invoice

    def gen(self, filename):
        """
        Generate the invoice into file

        :param filename: file in which the invoice will be written
        :type filename: string or File
        """
        pass


class NumberedCanvas(Canvas):
    def __init__(self, *args, **kwargs):
        Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        """add page info to each page (page x of y)"""
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            if num_pages > 1:
                self.draw_page_number(num_pages)
            Canvas.showPage(self)
        Canvas.save(self)

    def draw_page_number(self, page_count):
        self.setFont("DejaVu", 7)
        self.drawRightString(
            200*mm,
            20*mm,
            _("Page %(page_number)d of %(page_count)d") % {"page_number": self._pageNumber, "page_count": page_count},
        )


def prepare_invoice_draw(self):
    self.TOP = 260
    self.LEFT = 20

    pdfmetrics.registerFont(TTFont('DejaVu', FONT_PATH))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', FONT_BOLD_PATH))

    self.pdf = NumberedCanvas(self.filename, pagesize=letter)
    self._addMetaInformation(self.pdf)

    self.pdf.setFont('DejaVu', 15)
    self.pdf.setStrokeColorRGB(0, 0, 0)

    if self.invoice.currency:
        warnings.warn("currency attribute is deprecated, use currency_locale instead", DeprecationWarning)


def currency(amount, unit, locale):
    currency_string = format_currency(amount, unit, locale=locale)
    if locale == 'cs_CZ.UTF-8':
        currency_string = currency_string.replace(u",00", u",-")
    return currency_string


class SimpleInvoice(BaseInvoice):
    """
    Generator of simple invoice in PDF format

    :param invoice: the invoice
    :type invoice: Invoice
    """
    line_width = 62

    def gen(self, filename, generate_qr_code=False, appendix=None, appendix_title=None):
        """
        Generate the invoice into file

        :param filename: file in which the PDF simple invoice will be written
        :type filename: string or File
        :param generate_qr_code: should be QR code included in the PDF?
        :type generate_qr_code: boolean
        :param appendix: Markdown appended as extra pages (path to .md file or markdown text)
        :type appendix: string
        :param appendix_title: header text on appendix pages
        :type appendix_title: string
        """
        self.filename = filename
        if generate_qr_code:
            qr_builder = QrCodeBuilder(self.invoice)
        else:
            qr_builder = None

        self.qr_builder = qr_builder

        prepare_invoice_draw(self)

        # Texty
        self._drawMain()
        self._drawTitle()
        self._drawProvider(self.TOP - 6, self.LEFT + 3)
        self._drawClient(self.TOP - 30, self.LEFT + 91)
        self._drawPayment(self.TOP - 47, self.LEFT + 3)
        # Draw QR code (CZK: QR Platba, EUR: EPC QR code)
        if self.qr_builder and self.qr_builder.is_available():
            self._drawQR(self.TOP - 39.4, self.LEFT + 61, 75.0)
        self._drawDates(self.TOP - 10, self.LEFT + 91)
        self._drawItems(self.TOP - 80, self.LEFT)

        # self.pdf.setFillColorRGB(0, 0, 0)

        self.pdf.showPage()
        if appendix:
            from InvoiceGenerator.md_appendix import draw_md_pages, load_markdown
            draw_md_pages(self.pdf, load_markdown(appendix), title=appendix_title)  # calls save()
        else:
            self.pdf.save()
        if self.qr_builder:
            self.qr_builder.destroy()

    #############################################################
    # Draw methods
    #############################################################

    def _addMetaInformation(self, pdf):
        pdf.setCreator(self.invoice.provider.summary)
        pdf.setTitle(self.invoice.title)
        pdf.setAuthor(self.invoice.creator.name)

    def _drawTitle(self):
        # Up line
        self.pdf.drawString(self.LEFT*mm, self.TOP*mm, self.invoice.title)
        if not self.invoice.use_tax:
            self.pdf.drawString(
                (self.LEFT + 90) * mm,
                self.TOP*mm,
                _(u'Invoice num.: %s') % self.invoice.number,
            )
        else:
            self.pdf.drawString(
                (self.LEFT + 90) * mm,
                self.TOP*mm,
                _(u'Taxable invoice num.: %s') % self.invoice.number,
            )

    def _drawMain(self):
        # Borders
        self.pdf.rect(
            self.LEFT * mm,
            (self.TOP - 68) * mm,
            (self.LEFT + 156) * mm,
            65 * mm,
            stroke=True,
            fill=False,
        )

        path = self.pdf.beginPath()
        path.moveTo((self.LEFT + 88) * mm, (self.TOP - 3) * mm)
        path.lineTo((self.LEFT + 88) * mm, (self.TOP - 68) * mm)
        self.pdf.drawPath(path, True, True)

        path = self.pdf.beginPath()
        path.moveTo(self.LEFT * mm, (self.TOP - 39) * mm)
        path.lineTo((self.LEFT + 88) * mm, (self.TOP - 39) * mm)
        self.pdf.drawPath(path, True, True)

        path = self.pdf.beginPath()
        path.moveTo((self.LEFT + 88) * mm, (self.TOP - 27) * mm)
        path.lineTo((self.LEFT + 176) * mm, (self.TOP - 27) * mm)
        self.pdf.drawPath(path, True, True)

    def _drawAddress(self, top, left, width, height, header_string, address):
        # Nadpis stejný styl jako Platební informace
        self.pdf.setFont('DejaVu-Bold', 8)
        self.pdf.drawString(left * mm, (top - 2) * mm, header_string)
        # Obsah stejný styl jako Platební informace
        self.pdf.setFont('DejaVu', 6)
        text = self.pdf.beginText((left + 1) * mm, (top - 7) * mm)
        lines = address._get_contact_lines() + address._get_address_lines()
        # Poznámka (note) - správně zalomit na více řádků
        if address.note:
            for note_line in address.note.splitlines():
                lines.append(note_line)
        text.textLines(lines)
        self.pdf.drawText(text)

        if address.logo_filename:
            with Image.open(address.logo_filename) as im:
                height_img = 50.0
                width_img = float(im.size[0]) / (float(im.size[1])/height_img)
            self.pdf.drawImage(address.logo_filename, (left + 84) * mm - width_img, (top - 16) * mm, width_img, height_img, mask="auto")

    def _drawClient(self, TOP, LEFT):
        self._drawAddress(TOP, LEFT, 88, 41, _(u'Customer'), self.invoice.client)

    def _drawProvider(self, TOP, LEFT):
        self._drawAddress(TOP, LEFT, 88, 36, _(u'Provider'), self.invoice.provider)

    def _drawPayment(self, TOP, LEFT):
        self.pdf.setFont('DejaVu-Bold', 8)
        self.pdf.drawString(LEFT * mm, (TOP + 2) * mm, _(u'Payment information'))
        self.pdf.setFont('DejaVu', 6)

        text = self.pdf.beginText((LEFT) * mm, (TOP - 1) * mm)
        lines = []
        
        # Použití PaymentInfo objektu, pokud je dostupný
        if hasattr(self.invoice, 'payment_info') and self.invoice.payment_info:
            payment_info = self.invoice.payment_info
            
            # Číslo účtu
            if payment_info.bank_account:
                lines.append('%s: %s' % (_(u'Account n.'), payment_info.bank_account_str()))
            
            # Mezinárodní platební údaje
            if payment_info.iban:
                lines.append('%s: %s' % (_(u'IBAN'), payment_info.iban))
            if payment_info.swift:
                lines.append('%s: %s' % (_(u'SWIFT'), payment_info.swift))
            
            # Platební symboly
            if payment_info.variable_symbol:
                lines.append('%s: %s' % (_(u'Variable symbol'), payment_info.variable_symbol))
            if payment_info.specific_symbol:
                lines.append('%s: %s' % (_(u'Specific symbol'), payment_info.specific_symbol))
            
            
            # Informace o bance
            if payment_info.bank_name:
                lines.append('')
                lines.append('Bank: %s' % payment_info.bank_name)
            if payment_info.bank_address:
                lines.append(payment_info.bank_address)
            
            # Poznámka
            if payment_info.note:
                lines.append('')  # Prázdný řádek před poznámkou
                lines.append(payment_info.note)

        else:
            # Zpětná kompatibilita - použití starých atributů
            lines = [
                self.invoice.provider.bank_name,
                '%s: %s' % (_(u'Account n.'), self.invoice.provider.bank_account_str()),
            ]
            if self.invoice.variable_symbol:
                lines.append(
                    '%s: %s' % (_(u'Variable symbol'), self.invoice.variable_symbol),
                )
            if self.invoice.specific_symbol:
                lines.append(
                    '%s: %s' % (_(u'Specific symbol'), self.invoice.specific_symbol),
                )
            if self.invoice.iban:
                lines.append(
                    '%s: %s' % (_(u'IBAN'), self.invoice.iban),
                )
            if self.invoice.swift:
                lines.append(
                    '%s: %s' % (_(u'SWIFT'), self.invoice.swift),
                )
        
        text.textLines(lines)
        self.pdf.drawText(text)

    def _drawItemsHeader(self,  TOP,  LEFT):
        path = self.pdf.beginPath()
        path.moveTo(LEFT * mm, (TOP - 4) * mm)
        path.lineTo((LEFT + 176) * mm, (TOP - 4) * mm)
        self.pdf.drawPath(path, True, True)

        self.pdf.setFont('DejaVu-Bold', 7)
        self.pdf.drawString((LEFT + 1) * mm, (TOP - 2) * mm, _(u'List of items'))

        self.pdf.drawString((LEFT + 1) * mm, (TOP - 9) * mm, _(u'Description'))
        columns = self._itemColumns()
        headers = [
            ('units', _(u'Units')),
            ('price', _(u'Price per one')),
            ('discount', _(u'Discount')),
            ('total', _(u'Total price')),
            ('tax', _(u'Tax')),
            ('total_tax', _(u'Total price with tax')),
        ]
        for key, label in headers:
            if key in columns:
                self.pdf.drawRightString((LEFT + columns[key]) * mm, (TOP - 9) * mm, label)
        return 14

    def _itemColumns(self):
        """
        Description width and right edges of the item columns (mm from LEFT).
        The discount column is shown only when some item has a discount.
        """
        has_discount = any(item.discount_amount for item in self.invoice.items)
        if self.invoice.use_tax:
            if has_discount:
                return {'description': 58, 'units': 73, 'price': 93, 'discount': 113, 'total': 134, 'tax': 144, 'total_tax': 173}
            return {'description': 70, 'units': 85, 'price': 110, 'total': 134, 'tax': 144, 'total_tax': 173}
        if has_discount:
            return {'description': 88, 'units': 106, 'price': 128, 'discount': 150, 'total': 173}
        return {'description': 90, 'units': 118, 'price': 148, 'total': 173}

    def _drawItemDiscount(self, item, TOP, LEFT, i, right):
        """ Draw the discount cell of the item row; returns the new offset. """
        if not item.discount_amount:
            return i
        self.pdf.drawRightString(right * mm, (TOP - i) * mm, u'\u2212%s' % currency(item.discount_amount, self.invoice.currency, self.invoice.currency_locale))
        if not item.discount_fixed:
            i += 3.2
            rate = locale.format_string("%.2f", item.discount).rstrip('0').rstrip(locale.localeconv()['decimal_point'])
            self.pdf.setFont('DejaVu', 6)
            self.pdf.drawRightString(right * mm, (TOP - i) * mm, u'%s %%' % rate)
            self.pdf.setFont('DejaVu', 7)
        return i

    def _drawItems(self, TOP, LEFT):  # noqa
        # Items
        i = self._drawItemsHeader(TOP, LEFT)
        self.pdf.setFont('DejaVu', 7)

        items_are_with_tax = self.invoice.use_tax
        columns = self._itemColumns()

        # List
        will_wrap = False
        for item in self.invoice.items:
            if TOP - i < 30 * mm:
                will_wrap = True

            style = ParagraphStyle('normal', fontName='DejaVu', fontSize=7, leading=8)
            # Převedení \n na <br/> pro správné odřádkování
            description_with_breaks = item.description.replace('\n', '<br/>')
            p = Paragraph(description_with_breaks, style)
            pwidth, pheight = p.wrapOn(self.pdf, columns['description']*mm, 30*mm)
            i_add = max(float(pheight)/mm, 4.23)

            if will_wrap and TOP - i - i_add < 8 * mm:
                will_wrap = False
                self.pdf.rect(LEFT * mm, (TOP - i) * mm, (LEFT + 156) * mm, (i + 2) * mm, stroke=True, fill=False)  # 140,142
                self.pdf.showPage()

                i = self._drawItemsHeader(self.TOP, LEFT)
                TOP = self.TOP
                self.pdf.setFont('DejaVu', 7)

            # leading line
            path = self.pdf.beginPath()
            path.moveTo(LEFT * mm, (TOP - i + 3.5) * mm)
            path.lineTo((LEFT + 176) * mm, (TOP - i + 3.5) * mm)
            self.pdf.setLineWidth(0.1)
            self.pdf.drawPath(path, True, True)
            self.pdf.setLineWidth(1)

            i += i_add
            p.drawOn(self.pdf, (LEFT + 1) * mm, (TOP - i + 3) * mm)
            i -= 4.23
            if float(int(item.count)) == item.count:
                count = locale.format_string("%i", item.count, grouping=True)
            else:
                count = locale.format_string("%.2f", item.count, grouping=True)
            self.pdf.drawRightString((LEFT + columns['units']) * mm, (TOP - i) * mm, u'%s %s' % (count, item.unit))
            self.pdf.drawRightString((LEFT + columns['price']) * mm, (TOP - i) * mm, currency(item.price, self.invoice.currency, self.invoice.currency_locale))
            self.pdf.drawRightString((LEFT + columns['total']) * mm, (TOP - i) * mm, currency(item.total, self.invoice.currency, self.invoice.currency_locale))
            if 'tax' in columns:
                self.pdf.drawRightString((LEFT + columns['tax']) * mm, (TOP - i) * mm, '%.0f %%' % item.tax)
                self.pdf.drawRightString((LEFT + columns['total_tax']) * mm, (TOP - i) * mm, currency(item.total_tax, self.invoice.currency, self.invoice.currency_locale))
            if 'discount' in columns:
                i = self._drawItemDiscount(item, TOP, LEFT, i, LEFT + columns['discount'])
            i += 5

        if will_wrap:
            self.pdf.rect(LEFT * mm, (TOP - i) * mm, (LEFT + 156) * mm, (i + 2) * mm, stroke=True, fill=False)  # 140,142
            self.pdf.showPage()

            i = 0
            TOP = self.TOP
            self.pdf.setFont('DejaVu', 7)

        if self.invoice.rounding_result:
            path = self.pdf.beginPath()
            path.moveTo(LEFT * mm, (TOP - i) * mm)
            path.lineTo((LEFT + 176) * mm, (TOP - i) * mm)
            i += 5
            self.pdf.drawPath(path, True, True)
            self.pdf.drawString((LEFT + 1) * mm, (TOP - i) * mm, _(u'Rounding'))
            self.pdf.drawString((LEFT + 68) * mm, (TOP - i) * mm, currency(self.invoice.difference_in_rounding, self.invoice.currency, self.invoice.currency_locale))
            i += 3

        path = self.pdf.beginPath()
        path.moveTo(LEFT * mm, (TOP - i) * mm)
        path.lineTo((LEFT + 176) * mm, (TOP - i) * mm)
        self.pdf.drawPath(path, True, True)

        if not items_are_with_tax:
            self.pdf.setFont('DejaVu-Bold', 11)
            self.pdf.drawString((LEFT + 100) * mm, (TOP - i - 7) * mm, '%s: %s' % (_(u'Total'), currency(self.invoice.price, self.invoice.currency, self.invoice.currency_locale)))
        else:
            self.pdf.setFont('DejaVu-Bold', 6)
            self.pdf.drawString((LEFT + 1) * mm, (TOP - i - 2) * mm, _(u'Breakdown VAT'))
            vat_list, tax_list, total_list, total_tax_list = [_(u'VAT rate')], [_(u'Tax')], [_(u'Without VAT')], [_(u'With VAT')]
            for vat, items in self.invoice.generate_breakdown_vat().items():
                vat_list.append("%s%%" % locale.format_string('%.2f', vat))
                tax_list.append(currency(items['tax'], self.invoice.currency, self.invoice.currency_locale))
                total_list.append(currency(items['total'], self.invoice.currency, self.invoice.currency_locale))
                total_tax_list.append(currency(items['total_tax'], self.invoice.currency, self.invoice.currency_locale))

            self.pdf.setFont('DejaVu', 6)
            text = self.pdf.beginText((LEFT + 1) * mm, (TOP - i - 5) * mm)
            text.textLines(vat_list)
            self.pdf.drawText(text)

            text = self.pdf.beginText((LEFT + 11) * mm, (TOP - i - 5) * mm)
            text.textLines(tax_list)
            self.pdf.drawText(text)

            text = self.pdf.beginText((LEFT + 27) * mm, (TOP - i - 5) * mm)
            text.textLines(total_list)
            self.pdf.drawText(text)

            text = self.pdf.beginText((LEFT + 45) * mm, (TOP - i - 5) * mm)
            text.textLines(total_tax_list)
            self.pdf.drawText(text)

            # VAT note
            if self.invoice.client.vat_note:
                text = self.pdf.beginText((LEFT + 1) * mm, (TOP - i - 11) * mm)
                text.textLines([self.invoice.client.vat_note])
                self.pdf.drawText(text)

            self.pdf.setFont('DejaVu-Bold', 11)
            self.pdf.drawString(
                (LEFT + 100) * mm,
                (TOP - i - 14) * mm,
                u'%s: %s' % (_(u'Total with tax'), currency(self.invoice.price_tax, self.invoice.currency, self.invoice.currency_locale)),
            )

        if items_are_with_tax:
            self.pdf.rect(LEFT * mm, (TOP - i - 17) * mm, (LEFT + 156) * mm, (i + 19) * mm, stroke=True, fill=False)  # 140,142
        else:
            self.pdf.rect(LEFT * mm, (TOP - i - 11) * mm, (LEFT + 156) * mm, (i + 13) * mm, stroke=True, fill=False)  # 140,142

        self._drawCreator(TOP - i - 20, self.LEFT + 98)

    def _drawCreator(self, TOP, LEFT):
        height = 20*mm
        if self.invoice.creator.stamp_filename:
            with Image.open(self.invoice.creator.stamp_filename) as im:
                height = float(im.size[1]) / (float(im.size[0])/200.0)
                self.pdf.drawImage(self.invoice.creator.stamp_filename, (LEFT) * mm, (TOP - 2) * mm - height, 200, height, mask="auto")

        path = self.pdf.beginPath()
        path.moveTo((LEFT + 8) * mm, (TOP) * mm - height)
        path.lineTo((LEFT + self.line_width) * mm, (TOP) * mm - height)
        self.pdf.drawPath(path, True, True)

        self.pdf.drawString((LEFT + 10) * mm, (TOP - 5) * mm - height, '%s: %s' % (_(u'Creator'), self.invoice.creator.name))

    def _drawQR(self, TOP, LEFT, size=130.0):
        if self.qr_builder:
            qr_filename = self.qr_builder.filename
            # Only draw QR code if filename is available (CZK or EUR)
            if qr_filename:
                im = Image.open(qr_filename)
                height = float(im.size[1]) / (float(im.size[0]) / size)
                self.pdf.drawImage(
                    qr_filename,
                    LEFT * mm,
                    TOP * mm - height,
                    size,
                    height,
                )
                if getattr(self.qr_builder, 'qr_type', None) == 'epc':
                    self.pdf.setFont('DejaVu', 5)
                    self.pdf.drawCentredString(
                        LEFT * mm + size / 2,
                        TOP * mm - height - 1.3 * mm,
                        'EPC QR code (SEPA payment)',
                    )

    def _drawDates(self, TOP, LEFT):
        self.pdf.setFont('DejaVu', 10)
        top = TOP + 1
        items = []
        lang = get_lang()
        if self.invoice.date and self.invoice.use_tax:
            items.append((LEFT * mm, '%s: %s' % (_(u'Date of exposure taxable invoice'), format_date(self.invoice.date, locale=lang))))
        elif self.invoice.date and not self.invoice.use_tax:
            items.append((LEFT * mm, '%s: %s' % (_(u'Date of exposure'), format_date(self.invoice.date, locale=lang))))
        if self.invoice.payback:
            items.append((LEFT * mm, '%s: %s' % (_(u'Due date'), format_date(self.invoice.payback, locale=lang))))
        if self.invoice.taxable_date:
            items.append((LEFT * mm, '%s: %s' % (_(u'Taxable date'), format_date(self.invoice.taxable_date, locale=lang))))

        if self.invoice.paytype:
            items.append((LEFT * mm, '%s: %s' % (_(u'Paytype'), self.invoice.paytype)))

        for item in items:
            self.pdf.drawString(item[0], top * mm, item[1])
            top += -5


class CorrectingInvoice(SimpleInvoice):
    def gen(self, filename):
        """
        Generate the invoice into file

        :param filename: file in which the PDF correcting invoice will be written
        :type filename: string or File
        """
        self.filename = filename
        prepare_invoice_draw(self)

        # Texty
        self._drawMain()
        self._drawTitle()
        self._drawProvider(self.TOP - 10, self.LEFT + 3)
        self._drawClient(self.TOP - 39, self.LEFT + 91)
        self._drawPayment(self.TOP - 47, self.LEFT + 3)
        self.drawCorretion(self.TOP - 73, self.LEFT)
        self._drawDates(self.TOP - 10, self.LEFT + 91)
        self._drawItems(self.TOP - 82, self.LEFT)

        # self.pdf.setFillColorRGB(0, 0, 0)

        self.pdf.showPage()
        self.pdf.save()

    def _drawTitle(self):
        # Up line
        self.pdf.drawString(self.LEFT*mm, self.TOP*mm, self.invoice.title)
        self.pdf.drawString(
            (self.LEFT + 90) * mm,
            self.TOP*mm,
            _(u'Correcting document: %s') % self.invoice.number,
        )

    def drawCorretion(self, TOP, LEFT):
        self.pdf.setFont('DejaVu', 8)
        self.pdf.drawString(LEFT * mm, TOP * mm, _(u'Correction document for invoice: %s') % self.invoice.number)
        self.pdf.drawString(LEFT * mm, (TOP - 4) * mm, _(u'Reason to correction: %s') % self.invoice.reason)


class ProformaInvoice(SimpleInvoice):

    def _drawCreator(self, TOP, LEFT):
        return

    def _drawTitle(self):
        # Up line
        self.pdf.drawString(self.LEFT*mm, self.TOP*mm, self.invoice.title)
        self.pdf.drawString(
            (self.LEFT + 90) * mm,
            self.TOP*mm,
            _(u'Document num.: %s') % self.invoice.number,
        )

    def _drawDates(self, TOP, LEFT):
        self.pdf.setFont('DejaVu', 10)
        top = TOP + 1
        items = []
        if self.invoice.date:
            items.append((LEFT * mm, '%s: %s' % (_(u'Date of exposure'), self.invoice.date)))
        if self.invoice.payback:
            items.append((LEFT * mm, '%s: %s' % (_(u'Payback'), self.invoice.payback)))

        if self.invoice.paytype:
            items.append((LEFT * mm, '%s: %s' % (_(u'Paytype'),
                                                 self.invoice.paytype)))

        for item in items:
            self.pdf.drawString(item[0], top * mm, item[1])
            top += -5


class DeliveryNote(SimpleInvoice):
    """
    Delivery note generated from the same :class:`Invoice` object.

    Uses the provider, client (incl. logo) and items of the invoice, prices are not shown.
    Serial numbers are taken from ``Item.serial_number``.

    Example::

        DeliveryNote(invoice).gen('AM-261102-DL.pdf', place='Praha 10', transport='osobní odběr')
    """

    def gen(self, filename, number=None, date=None, place='', transport='', notes=None,
            skip_zero_price=True, sign=True):
        """
        Generate the delivery note into file

        :param filename: file in which the PDF delivery note will be written
        :param number: delivery note number, default ``<invoice number>-DL``
        :param date: date of delivery, default ``invoice.date``
        :param place: place of delivery
        :param transport: shipping method
        :param notes: list of note lines, default reference to the invoice
        :param skip_zero_price: do not list items with zero price (e.g. personal pickup)
        :param sign: draw the creator's stamp/signature at "Handed over by"
        """
        self.filename = filename
        self.number = number or '%s-DL' % self.invoice.number
        self.date = date or self.invoice.date
        self.place = place
        self.transport = transport
        self.notes = [_(u'Goods for invoice %s.') % self.invoice.number] if notes is None else notes
        self.skip_zero_price = skip_zero_price
        self.sign = sign
        self.qr_builder = None

        prepare_invoice_draw(self)

        self._drawTitle()
        self._drawMain()
        self._drawProvider(self.TOP - 6, self.LEFT + 3)
        self._drawClient(self.TOP - 6, self.LEFT + 91)
        self._drawDelivery(self.TOP - 47, self.LEFT + 3)
        bottom = self._drawItems(self.TOP - 66, self.LEFT)
        bottom = self._drawNotes(bottom - 6, self.LEFT)
        self._drawSignatures(bottom - 30, self.LEFT)

        self.pdf.showPage()
        self.pdf.save()

    def _addMetaInformation(self, pdf):
        pdf.setCreator(self.invoice.provider.summary)
        pdf.setTitle('%s %s' % (_(u'Delivery note'), self.number))
        pdf.setAuthor(self.invoice.creator.name)

    def _drawTitle(self):
        self.pdf.drawString(self.LEFT * mm, self.TOP * mm, _(u'DELIVERY NOTE'))
        self.pdf.drawString((self.LEFT + 90) * mm, self.TOP * mm, _(u'Delivery note num.: %s') % self.number)

    def _drawMain(self):
        # address boxes
        self.pdf.rect(self.LEFT * mm, (self.TOP - 40) * mm, 176 * mm, 37 * mm, stroke=True, fill=False)
        path = self.pdf.beginPath()
        path.moveTo((self.LEFT + 88) * mm, (self.TOP - 3) * mm)
        path.lineTo((self.LEFT + 88) * mm, (self.TOP - 40) * mm)
        self.pdf.drawPath(path, True, True)
        # delivery info box
        self.pdf.rect(self.LEFT * mm, (self.TOP - 58) * mm, 176 * mm, 18 * mm, stroke=True, fill=False)

    def _drawDelivery(self, TOP, LEFT):
        lang = get_lang()
        self.pdf.setFont('DejaVu', 9)
        rows = [
            ((_(u'Date of delivery'), format_date(self.date, locale=lang)), (_(u'For invoice'), self.invoice.number)),
            ((_(u'Place of delivery'), self.place), (_(u'Shipping method'), self.transport)),
        ]
        top = TOP
        for left_cell, right_cell in rows:
            for x, (label, value) in ((LEFT, left_cell), (LEFT + 88, right_cell)):
                if value:
                    self.pdf.drawString(x * mm, top * mm, '%s: %s' % (label, value))
            top -= 6

    def _delivered_items(self):
        for item in self.invoice.items:
            if self.skip_zero_price and not item.price:
                continue
            yield item

    def _drawItems(self, TOP, LEFT):
        self.pdf.setFont('DejaVu-Bold', 7)
        self.pdf.drawString((LEFT + 1) * mm, (TOP - 2) * mm, _(u'List of items'))
        path = self.pdf.beginPath()
        path.moveTo(LEFT * mm, (TOP - 4) * mm)
        path.lineTo((LEFT + 176) * mm, (TOP - 4) * mm)
        self.pdf.drawPath(path, True, True)
        self.pdf.drawString((LEFT + 1) * mm, (TOP - 9) * mm, _(u'No.'))
        self.pdf.drawString((LEFT + 8) * mm, (TOP - 9) * mm, _(u'Description'))
        self.pdf.drawRightString((LEFT + 173) * mm, (TOP - 9) * mm, _(u'Quantity'))

        style = ParagraphStyle('normal', fontName='DejaVu', fontSize=7, leading=8)
        i = 14
        for n, item in enumerate(self._delivered_items(), 1):
            text = item.description.replace('\n', '<br/>')
            if item.serial_number:
                text += '<br/>%s: %s' % (_(u'Serial no.'), item.serial_number)
            p = Paragraph(text, style)
            pwidth, pheight = p.wrapOn(self.pdf, 140 * mm, 50 * mm)
            i_add = max(float(pheight) / mm, 4.23)

            path = self.pdf.beginPath()
            path.moveTo(LEFT * mm, (TOP - i + 3.5) * mm)
            path.lineTo((LEFT + 176) * mm, (TOP - i + 3.5) * mm)
            self.pdf.setLineWidth(0.1)
            self.pdf.drawPath(path, True, True)
            self.pdf.setLineWidth(1)

            i += i_add
            y = (TOP - i + 3) * mm
            p.drawOn(self.pdf, (LEFT + 8) * mm, y)
            baseline = y + pheight - 7  # first line of the description

            self.pdf.setFont('DejaVu', 7)
            self.pdf.drawString((LEFT + 1) * mm, baseline, '%d.' % n)
            if float(int(item.count)) == item.count:
                count = locale.format_string("%i", item.count, grouping=True)
            else:
                count = locale.format_string("%.2f", item.count, grouping=True)
            self.pdf.drawRightString((LEFT + 173) * mm, baseline, u'%s %s' % (count, item.unit))
            i += 1.5

        self.pdf.rect(LEFT * mm, (TOP - i) * mm, 176 * mm, (i + 2) * mm, stroke=True, fill=False)
        return TOP - i

    def _drawNotes(self, TOP, LEFT):
        if not self.notes:
            return TOP
        self.pdf.setFont('DejaVu-Bold', 8)
        self.pdf.drawString(LEFT * mm, TOP * mm, _(u'Notes'))
        text = self.pdf.beginText(LEFT * mm, (TOP - 4) * mm)
        text.setFont('DejaVu', 7)
        text.textLines(self.notes)
        self.pdf.drawText(text)
        return TOP - 4 - 3 * len(self.notes)

    def _drawSignatures(self, TOP, LEFT):
        lang = get_lang()
        self.pdf.setFont('DejaVu', 8)
        stamp = self.invoice.creator.stamp_filename
        if self.sign and stamp and os.path.exists(stamp):
            im = Image.open(stamp)
            width = 50 * mm
            height = float(im.size[1]) / (float(im.size[0]) / width)
            self.pdf.drawImage(stamp, (LEFT + 5) * mm, (TOP + 1) * mm, width, height, mask="auto")
        for x, lines in (
            (LEFT, ['%s: %s' % (_(u'Handed over by'), self.invoice.creator.name),
                    '%s: %s' % (_(u'Date'), format_date(self.date, locale=lang))]),
            (LEFT + 106, [_(u'Received by (name, signature)') + ':', '%s:' % _(u'Date')]),
        ):
            path = self.pdf.beginPath()
            path.moveTo(x * mm, TOP * mm)
            path.lineTo((x + 70) * mm, TOP * mm)
            self.pdf.drawPath(path, True, True)
            for k, line in enumerate(lines):
                self.pdf.drawString(x * mm, (TOP - 5 - 5 * k) * mm, line)
