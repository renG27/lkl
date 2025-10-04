# -*- coding: utf-8 -*-
import logging
from odoo.exceptions import ValidationError
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)

class AlfaJobWIP(models.Model):
    _name = 'alfa.job.wip'
    _description = 'Alfa Work In Progress (Chatter)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    # --- Field-field yang sudah ada ---
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    name = fields.Char(string='Job Order Number', required=True, readonly=True, default='New')
    job_name = fields.Char(string="Job Name", related="quotation_id.service_id.name", store=True, readonly=True)
    project_description = fields.Char(string="Project Description", related="quotation_id.description", store=True, readonly=True)
    partner_id = fields.Many2one('res.partner', string='Customer')
    quotation_id = fields.Many2one('alfa.job.quotation', string='Source Quotation')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('closed', 'Closed'),
    ], string='Status', default='draft', tracking=True)

    funding_goal = fields.Float(string="Funding Goal", readonly=True, tracking=True)
    funding_amount = fields.Float(string='Total Paid Funding', compute='_compute_totals', store=True, readonly=True)
    funding_ids = fields.One2many('alfa.investor.funding', 'wip_id', string='Funding Transactions')
    funding_count = fields.Integer(compute='_compute_totals', store=True)
    vendor_bill_ids = fields.One2many('alfa.project.vendor.bill', 'wip_id', string='Vendor Bills')
    bill_count = fields.Integer(string='Paid Bill Count', compute='_compute_totals', store=True)
    total_bill_amount = fields.Float(string="Total Paid Billed", compute='_compute_totals', store=True, readonly=True)
    # customer_payment_ids = fields.One2many('alfa.customer.payment', 'wip_id', string='Customer Payments')
    # payment_count = fields.Integer(string='Paid Payment Count', compute='_compute_totals', store=True)
    # total_payment_amount = fields.Float(string="Total Customer Payments", compute='_compute_totals', store=True, readonly=True)

    # --- Field Baru untuk Driver dan Delivery ---
    driver_id = fields.Many2one('res.users', string='Driver', tracking=True)
    delivery_status = fields.Selection(
        string='Delivery Status',
        related='delivery_order_ids.delivery_state',
        readonly=True,
        store=True
    )
    delivery_order_ids = fields.One2many('alfa.delivery.order', 'wip_id', string='Delivery Orders')
    delivery_order_count = fields.Integer(compute='_compute_delivery_order_count', string="Delivery Count")

        # ==================== KODE BARU UNTUK BUTTON BOX INVOICE ====================
    
    # 1. Field relasi untuk menghubungkan ke invoice
    invoice_ids = fields.One2many('alfa.customer.invoice', 'wip_id', string='Customer Invoices')
    
    # 2. Field untuk menghitung jumlah invoice terkait
    invoice_count = fields.Integer(string='Invoices', compute='_compute_invoice_count')

    # 3. Fungsi untuk menghitung jumlah invoice
    def _compute_invoice_count(self):
        for job in self:
            job.invoice_count = len(job.invoice_ids)
            
    # 4. Fungsi yang akan dipanggil oleh tombol untuk menampilkan invoice
    def action_view_invoices(self):
        self.ensure_one()
        return {
            'name': 'Customer Invoices',
            'type': 'ir.actions.act_window',
            'res_model': 'alfa.customer.invoice',
            'view_mode': 'tree,form',
            'domain': [('wip_id', '=', self.id)],
            'context': {'default_wip_id': self.id}
        }
        
    # ==========================================================================


    def _compute_delivery_order_count(self):
        for rec in self:
            rec.delivery_order_count = len(rec.delivery_order_ids)
    
    @api.depends(
        'funding_ids.state', 'funding_ids.amount',
        'vendor_bill_ids.state', 'vendor_bill_ids.amount',
        # 'customer_payment_ids.state', 'customer_payment_ids.amount'
    )
    def _compute_totals(self):
        for wip in self:
            paid_funding = wip.funding_ids.filtered(lambda f: f.state == 'paid')
            paid_bills = wip.vendor_bill_ids.filtered(lambda b: b.state == 'paid')
            # paid_payments = wip.customer_payment_ids.filtered(lambda p: p.state == 'paid')
            wip.funding_amount = sum(paid_funding.mapped('amount'))
            wip.funding_count = len(paid_funding)
            wip.total_bill_amount = sum(paid_bills.mapped('amount'))
            wip.bill_count = len(paid_bills)
            # wip.total_payment_amount = sum(paid_payments.mapped('amount'))
            # wip.payment_count = len(paid_payments)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('alfa.job.wip.chatter') or 'New'
        return super(AlfaJobWIP, self).create(vals_list)

    # --- Tombol Aksi ---
    def action_start_job(self):
        for job in self:
            if not job.driver_id:
                raise ValidationError(_("Anda harus menugaskan seorang Driver sebelum memulai pekerjaan ini."))
            
            # Buat Delivery Order jika belum ada
            if not job.delivery_order_ids:
                self.env['alfa.delivery.order'].create({'wip_id': job.id})
            
            job.write({'state': 'in_progress'})
        return True

    def action_finish_job(self):
        self.write({'state': 'done'})

    def action_reset_to_draft(self):
        self.write({'state': 'draft'})

    def action_view_delivery_orders(self):
        self.ensure_one()
        return {
            'name': 'Delivery Order',
            'type': 'ir.actions.act_window',
            'res_model': 'alfa.delivery.order',
            'view_mode': 'tree,form',
            'domain': [('wip_id', '=', self.id)],
        }