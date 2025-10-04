# -*- coding: utf-8 -*-

from odoo import models, fields, api

class AlfaJobQuotation(models.Model):
    _name = 'alfa.job.quotation'
    _description = 'Alfa Job Quotation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Quotation Number', required=True, readonly=True, default='New')
    partner_id = fields.Many2one('res.partner', string='Customer', required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('approved', 'Approved'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    service_id = fields.Many2one('alfa.job.service', string='Service', required=True)
    description = fields.Char(string='Description')
    quantity = fields.Float(string='Quantity', default=1.0)
    cost = fields.Float(string='Biaya Layanan')
    
    # New computed field
    approved_cost = fields.Float(string="Approved Biaya Layanan", compute='_compute_approved_cost', store=True)
    
    job_order_ids = fields.One2many('alfa.job.wip', 'quotation_id', string='Job Orders')
    job_order_count = fields.Integer(string='Job Order Count', compute='_compute_job_order_count')

    @api.depends('cost', 'state')
    def _compute_approved_cost(self):
        """Copies the cost to a new field only if the state is 'approved'."""
        for quotation in self:
            if quotation.state == 'approved':
                quotation.approved_cost = quotation.cost
            else:
                quotation.approved_cost = 0.0

    @api.onchange('service_id')
    def _onchange_service_id(self):
        """Automatically sets the cost when the service is selected."""
        if self.service_id:
            self.cost = self.service_id.cost

    def _compute_job_order_count(self):
        for quotation in self:
            quotation.job_order_count = len(quotation.job_order_ids)

    def action_send(self):
        self.write({'state': 'sent'})
        return True

    def action_approve(self):
        for quotation in self:
            if quotation.name == 'New':
                quotation.name = self.env['ir.sequence'].next_by_code('alfa.job.quotation.chatter') or 'New'

            job_cost = quotation.cost
            
            self.env['alfa.job.wip'].create({
                'partner_id': quotation.partner_id.id,
                'quotation_id': quotation.id,
                'funding_goal': job_cost,
                'job_name': quotation.service_id.name,
                'project_description': quotation.description,
            })
            quotation.write({'state': 'approved'})
        return True

        # START OF NEW/MODIFIED CODE
    @api.model_create_multi
    def create(self, vals_list):
        quotations = super().create(vals_list)
        customer_tag = self.env.ref('investment_tracking_chatter.res_partner_category_customer', raise_if_not_found=False)
        if customer_tag:
            # Automatically add the 'Customer' tag to the partner
            partners_to_tag = quotations.mapped('partner_id').filtered(lambda p: customer_tag.id not in p.category_id.ids)
            if partners_to_tag:
                partners_to_tag.write({'category_id': [(4, customer_tag.id)]})
        return quotations

    def write(self, vals):
        res = super().write(vals)
        if 'partner_id' in vals:
            customer_tag = self.env.ref('investment_tracking_chatter.res_partner_category_customer', raise_if_not_found=False)
            if customer_tag:
                # Automatically add the 'Customer' tag if the partner is changed
                partners_to_tag = self.mapped('partner_id').filtered(lambda p: customer_tag.id not in p.category_id.ids)
                if partners_to_tag:
                    partners_to_tag.write({'category_id': [(4, customer_tag.id)]})
        return res
    # END OF NEW/MODIFIED COD