# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AlfaCustomerInvoice(models.Model):
    _name = 'alfa.customer.invoice'
    _description = 'Customer Invoice for Alfa Project'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name desc'

    # === Field Utama ===
    name = fields.Char(
        string='Invoice Number',
        required=True,
        readonly=True,
        default='New',
        copy=False
    )
    wip_id = fields.Many2one(
        'alfa.job.wip',
        string='Job Order',
        required=True,
        states={'posted': [('readonly', True)]}
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        related='wip_id.partner_id',
        store=True,
        readonly=True
    )
    
    # === Field Baru Sesuai Contoh PDF ===
    salesperson_id = fields.Many2one('res.users', string='Sales', default=lambda self: self.env.user)
    ship_to_address = fields.Text(string='Ship To Address')
    special_notes = fields.Text(string='Special Notes & Instructions')

    # ==================== KODE BARU UNTUK INFO BANK & TTD ====================
    bank_account_number = fields.Char(string='Bank Account Number', default='7221111234')
    bank_name = fields.Char(string='Bank Name', default='BCA')
    bank_account_holder = fields.Char(string='Account Holder Name', default='ALFA OMEGA SUKSES PT')
    
    signer_name = fields.Char(string='Signer Name', default='Melisa Ostine')
    signer_position = fields.Char(string='Signer Position', default='F&A MANAGER')
    # =======================================================================

    # === Field Tanggal & Keuangan (DIPERBARUI) ===
    invoice_date = fields.Date(
        string='Invoice Date',
        required=True,
        default=fields.Date.context_today,
        states={'posted': [('readonly', True)]}
    )
    due_date = fields.Date(
        string='Due Date',
        states={'posted': [('readonly', True)]}
    )
    
    # Total Amount sekarang dihitung otomatis
    amount_total = fields.Float(
        string='Grand Total',
        compute='_compute_amount',
        store=True,
        tracking=True
    )
    
    # === Field Relasi ke Baris Invoice ===
    invoice_line_ids = fields.One2many('alfa.customer.invoice.line', 'invoice_id', string='Invoice Lines')
    
    # === Field Status ===
    state = fields.Selection([
        ('draft', 'Draft'),
        ('posted', 'Posted'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    # === Fungsi Compute untuk Total ===
    @api.depends('invoice_line_ids.line_total')
    def _compute_amount(self):
        """Menghitung total dari semua baris invoice."""
        for inv in self:
            inv.amount_total = sum(inv.invoice_line_ids.mapped('line_total'))

    # === Method & Tombol Aksi ===
    def action_post(self):
        if any(not inv.invoice_line_ids for inv in self):
            raise UserError(_('Please add at least one invoice line.'))
        self.write({'state': 'posted'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})

    def action_mark_as_paid(self):
        self.write({'state': 'paid'})
        
    def action_cancel(self):
        self.write({'state': 'cancelled'})
        
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('alfa.customer.invoice') or 'New'
        return super(AlfaCustomerInvoice, self).create(vals_list)

# ==================== MODEL BARU UNTUK BARIS INVOICE ====================
class AlfaCustomerInvoiceLine(models.Model):
    _name = 'alfa.customer.invoice.line'
    _description = 'Customer Invoice Line'

    invoice_id = fields.Many2one('alfa.customer.invoice', string='Invoice Reference', required=True, ondelete='cascade')
    
    name = fields.Text(string='Description', required=True)
    quantity = fields.Float(string='Qty', default=1.0)
    unit_price = fields.Float(string='Unit Price')
    
    line_total = fields.Float(string='Line Total', compute='_compute_line_total', store=True)

    @api.depends('quantity', 'unit_price')
    def _compute_line_total(self):
        for line in self:
            line.line_total = line.quantity * line.unit_price
# =======================================================================