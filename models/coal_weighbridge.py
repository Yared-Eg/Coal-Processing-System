# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import ValidationError

import logging
_logger = logging.getLogger(__name__)


class CoalWeighbridge(models.Model):
    _name = 'coal.weighbridge'
    _description = 'Coal Weighbridge'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
    )
    production_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        required=True,
        tracking=True,
        domain="[('state', 'not in', ['done', 'cancel'])]",
    )
    date = fields.Datetime(
        string='Weighbridge Date',
        default=fields.Datetime.now,
        required=True,
        tracking=True,
    )
    operator_id = fields.Many2one(
        'res.users',
        string='Operator',
        default=lambda self: self.env.user,
        tracking=True,
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Recorded'),
    ], default='draft', string='Status', tracking=True)

    line_ids = fields.One2many(
        'coal.weighbridge.line',
        'weighbridge_id',
        string='Product Weights',
    )
    notes = fields.Text(string='Notes')

    # ─── Computed Summary ───
    total_net_weight = fields.Float(
        string='Total Net Weight (MT)',
        compute='_compute_totals',
        store=True,
    )
    product_grade = fields.Selection(
        string='Grade',
        related='production_id.x_coal_grade',
        readonly=True,
    )

    @api.depends('line_ids.net_weight')
    def _compute_totals(self):
        for rec in self:
            rec.total_net_weight = sum(rec.line_ids.mapped('net_weight'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('coal.weighbridge') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        """Mark weights as recorded and sync to MO."""
        for rec in self:
            if not rec.line_ids:
                raise ValidationError("⚠️ Please add at least one product weight line before confirming.")
            
            zero_lines = rec.line_ids.filtered(lambda l: l.net_weight <= 0)
            if zero_lines:
                names = ', '.join(zero_lines.mapped('product_id.name'))
                raise ValidationError(f"⚠️ Net weight must be greater than zero for: {names}")

            rec.state = 'done'
            rec.message_post(body="⚖️ <b>Weighbridge Recorded</b> — weights confirmed and synced to MO.")

            # Sync to MO via aggregated totals
            if rec.production_id:
                rec.production_id.action_sync_weighbridge_totals()

    def action_reset_draft(self):
        """Reset to draft for corrections."""
        for rec in self:
            rec.state = 'draft'

class CoalWeighbridgeLine(models.Model):
    _name = 'coal.weighbridge.line'
    _description = 'Coal Weighbridge Line'
    _order = 'product_type, id'

    weighbridge_id = fields.Many2one(
        'coal.weighbridge',
        string='Weighbridge',
        required=True,
        ondelete='cascade',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True,
    )
    product_type = fields.Selection([
        ('coarse', 'Clean Coal – Coarse'),
        ('fine', 'Clean Coal – Fine'),
        ('reject', 'Reject / Discard'),
        ('other', 'Other'),
    ], string='Type', required=True, default='coarse')

    gross_weight = fields.Float(string='Gross Weight (MT)', digits=(12, 3))
    tare_weight = fields.Float(string='Tare Weight (MT)', digits=(12, 3))
    net_weight = fields.Float(
        string='Net Weight (MT)',
        compute='_compute_net_weight',
        store=True,
        digits=(12, 3),
    )
    vehicle_number = fields.Char(string='Vehicle / Container #')
    lot_id = fields.Many2one('stock.lot', string='Lot/Batch')

    @api.depends('gross_weight', 'tare_weight')
    def _compute_net_weight(self):
        for line in self:
            line.net_weight = max(0.0, line.gross_weight - line.tare_weight)
