# -*- coding: utf-8 -*-

from odoo import models, fields, api

class AlfaDeliveryOrder(models.Model):
    _name = 'alfa.delivery.order'
    _description = 'Delivery Order for Driver'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    

    # --- Field Inti ---
    name = fields.Char(string='Delivery Order No', readonly=True, default='New', copy=False, index=True)
    wip_id = fields.Many2one('alfa.job.wip', string='Job Order', required=True, ondelete='cascade')
    
    # --- Field Terkait dari Job Order ---
    job_name = fields.Char(related='wip_id.job_name', readonly=True, store=True)
    partner_id = fields.Many2one(related='wip_id.partner_id', string="Customer", readonly=True, store=True)
    driver_id = fields.Many2one(related='wip_id.driver_id', readonly=False, string="Assigned Driver", store=True)
    
    delivery_state = fields.Selection([
        ('ready', 'Ready for Delivery'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('failed', 'Delivery Failed'),
    ], string='Delivery Status', default='ready', tracking=True)

    # --- Field untuk Surat Jalan ---
    no_polisi = fields.Char(string='No Polisi', tracking=True)
    jenis_kendaraan = fields.Char(string='Jenis Kendaraan', tracking=True)
    pelayaran_depo = fields.Char(string='Pelayaran / Depo Empty', tracking=True)
    stack_full_di = fields.Char(string='Stack Full Di', tracking=True)

    # --- Field Terkait untuk Informasi di Surat Jalan ---
    penerima_name = fields.Char(string='Penerima', related='partner_id.name', store=True, readonly=True)
    transporter_name = fields.Char(string='Transporter', related='driver_id.partner_id.name', store=True, readonly=True)
    
    # ==================== KODE BARU UNTUK DETAIL BARANG ====================
    delivery_line_ids = fields.One2many('alfa.delivery.order.line', 'delivery_order_id', string='Detail Barang')
    # =======================================================================
    
    # --- Tombol Aksi ---
    def action_start_transit(self):
        self.write({'delivery_state': 'in_transit'})

    def action_mark_delivered(self):
        self.write({'delivery_state': 'delivered'})

    def action_mark_failed(self):
        self.write({'delivery_state': 'failed'})

    # --- Fungsi untuk Penomoran Otomatis ---
   # Field untuk mengambil data tagihan dari Job Order induknya
    related_vendor_bill_ids = fields.One2many(
        related='wip_id.vendor_bill_ids',
        string="Vendor Bills from Job Order"
    )

    # Field untuk menghitung jumlah tagihan untuk ditampilkan di button box
    bill_count = fields.Integer(string='Vendor Bills', compute='_compute_bill_count')

    # Fungsi untuk menghitung jumlah tagihan
    def _compute_bill_count(self):
        for delivery in self:
            delivery.bill_count = len(delivery.related_vendor_bill_ids)

    # Fungsi yang akan dipanggil saat button box di-klik
    def action_view_related_bills(self):
        self.ensure_one()
        # Mengembalikan action untuk membuka tree/form view dari vendor bill
        return {
            'name': 'Vendor Bills',
            'type': 'ir.actions.act_window',
            'res_model': 'alfa.project.vendor.bill',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.related_vendor_bill_ids.ids)],
            'context': {'default_wip_id': self.wip_id.id}
        }

# ==================== MODEL BARU UNTUK DETAIL BARANG ====================
class AlfaDeliveryOrderLine(models.Model):
    _name = 'alfa.delivery.order.line'
    _description = 'Delivery Order Line'

    delivery_order_id = fields.Many2one('alfa.delivery.order', string='Delivery Order Reference', required=True, ondelete='cascade')
    
    tujuan = fields.Char(string='Tujuan')
    no_container = fields.Char(string='No Container')
    jenis_barang = fields.Char(string='Jenis Barang')
    jumlah = fields.Float(string='Jumlah')
    tonase_cbm = fields.Char(string='Tonase/CBM')
    keterangan = fields.Char(string='Keterangan')
# =======================================================================