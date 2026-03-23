# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    """Extend Purchase Order with Coal Quality Specifications"""
    _inherit = 'purchase.order'

    # ============================================
    # QUALITY SPECIFICATION FIELDS
    # ============================================
    transaction_type = fields.Selection([
        ('spot', 'Spot Purchase'),
        ('contract', 'Contract Purchase'),
        ('tender', 'Tender/Bid'),
    ], string='Transaction Type', default='spot', tracking=True)
    
    agreement_ref = fields.Char(
        string='Agreement Reference',
        help='Contract or Agreement reference number'
    )
    
    # Quality Specifications (As-Received Basis)
    gcv_base = fields.Float(
        string='GCV Base (kcal/kg)',
        digits=(10, 2),
        help='Typical/Base Gross Calorific Value for pricing.'
    )
    gcv_rejection_limit = fields.Float(
        string='GCV Rejection Limit',
        digits=(10, 2),
        help='Minimum GCV below which coal will be rejected'
    )
    
    # Ash Specs
    ash_typical = fields.Float(
        string='Ash Typical (%)',
        digits=(10, 2),
        help='Typical/Target ash content percentage (e.g. 25%)'
    )
    ash_reject_limit = fields.Float(
        string='Ash Reject Limit (%)',
        digits=(10, 2),
        help='Maximum ash content for rejection (e.g. 35%)'
    )
    
    # Moisture Specs
    moisture_typical = fields.Float(
        string='Moisture Typical (%)',
        digits=(10, 2),
        help='Typical/Target total moisture percentage (e.g. 10%)'
    )
    moisture_reject_limit = fields.Float(
        string='Moisture Reject Limit (%)',
        digits=(10, 2),
        help='Maximum total moisture for rejection (e.g. 20%)'
    )
    volatile_max = fields.Float(
        string='Volatile Max (%)',
        digits=(10, 2),
        help='Maximum allowable volatile matter percentage'
    )
    sulfur_max = fields.Float(
        string='Sulfur Max (%)',
        digits=(10, 2),
        help='Maximum allowable total sulfur percentage'
    )
    top_size_max = fields.Float(
        string='Top Size Max (mm)',
        digits=(10, 2),
        help='Maximum nominal top size in millimeters'
    )
    
    # Lab & Testing
    lab_authority = fields.Selection([
        ('seller', 'Seller Lab'),
        ('buyer', 'Buyer Lab (ET Mineral Development S.C.)'),
        ('third_party', 'Third Party Lab'),
        ('joint', 'Joint Sampling'),
    ], string='Lab Authority', default='buyer',
       help='Which laboratory results are used for final settlement')
    
    # Delivery Terms
    delivery_location_id = fields.Many2one(
        'stock.location',
        string='Delivery Location',
        domain=[('usage', '=', 'internal')],
        help='Where the coal will be delivered'
    )
    
    # Quality Status Tracking
    quality_status = fields.Selection([
        ('pending', 'Pending Analysis'),
        ('approved', 'Quality Approved'),
        ('rejected', 'Quality Rejected'),
        ('partial', 'Partially Approved'),
    ], string='Quality Status', default='pending', tracking=True)
    
    quality_approved_by = fields.Many2one(
        'res.users',
        string='Quality Approved By'
    )
    quality_approved_date = fields.Datetime(
        string='Quality Approval Date'
    )
    
    # Bill Creation Status
    bill_created = fields.Boolean(
        string='Vendor Bill Created',
        default=False,
        readonly=True
    )

    def action_approve_quality(self):
        """Approve quality and trigger vendor bill creation"""
        for order in self:
            if order.quality_status == 'approved':
                raise UserError(_('Quality is already approved for this order.'))
            
            order.write({
                'quality_status': 'approved',
                'quality_approved_by': self.env.user.id,
                'quality_approved_date': fields.Datetime.now(),
            })
            
            # Create vendor bill automatically
            order._create_vendor_bill_on_quality_approval()
        
        return True

    def action_reject_quality(self):
        """Reject quality - no bill will be created"""
        for order in self:
            order.write({
                'quality_status': 'rejected',
                'quality_approved_by': self.env.user.id,
                'quality_approved_date': fields.Datetime.now(),
            })
        return True

    def _create_vendor_bill_on_quality_approval(self):
        """Create vendor bill after quality approval for raw coal purchases"""
        self.ensure_one()
        
        if self.bill_created:
            return False
        
        # Check if there are confirmed receipts (GRNs)
        pickings = self.picking_ids.filtered(lambda p: p.state == 'done')
        if not pickings:
            raise UserError(_('No confirmed receipts (GRN) found. Cannot create vendor bill.'))
        
        # Create the vendor bill
        invoice_vals = self._prepare_vendor_bill_vals()
        if invoice_vals:
            bill = self.env['account.move'].create(invoice_vals)
            self.bill_created = True
            
            # Post message
            self.message_post(
                body=_('Vendor Bill %s created automatically after quality approval.') % bill.name,
                message_type='notification'
            )
            
            return bill
        return False

    def _prepare_vendor_bill_vals(self):
        """Prepare values for vendor bill creation"""
        self.ensure_one()
        
        invoice_lines = []
        for line in self.order_line:
            # Get received quantity from stock moves
            received_qty = sum(
                move.quantity 
                for move in line.move_ids.filtered(lambda m: m.state == 'done')
            )
            
            if received_qty > 0:
                invoice_lines.append((0, 0, {
                    'product_id': line.product_id.id,
                    'name': line.name,
                    'quantity': received_qty,
                    'price_unit': line.price_unit,
                    'product_uom_id': (getattr(line, 'product_uom', False) or 
                                       getattr(line.product_id, 'uom_po_id', False) or 
                                       line.product_id.uom_id).id,
                    'purchase_line_id': line.id,
                }))
        
        if not invoice_lines:
            return False
        
        return {
            'move_type': 'in_invoice',
            'partner_id': self.partner_id.id,
            'invoice_origin': self.name,
            'invoice_date': fields.Date.today(),
            'ref': f"{self.name} - Quality Approved",
            'purchase_id': self.id,
            'invoice_line_ids': invoice_lines,
            'narration': f"Auto-generated from PO {self.name} after quality approval.\n"
                        f"Agreement Ref: {self.agreement_ref or 'N/A'}\n"
                        f"GCV Base: {self.gcv_base} kcal/kg\n"
                        f"Quality Status: APPROVED"
        }


class PurchaseOrderLine(models.Model):
    """Extend Purchase Order Line with quality specs"""
    _inherit = 'purchase.order.line'
    
    # Line-level quality specs (can override PO header)
    line_gcv_base = fields.Float(
        string='Line GCV Base',
        digits=(10, 2),
        help='GCV specification for this specific product line'
    )
    line_ash_max = fields.Float(
        string='Line Ash Max (%)',
        digits=(10, 2)
    )
    line_moisture_max = fields.Float(
        string='Line Moisture Max (%)',
        digits=(10, 2)
    )
