# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError

class StockLot(models.Model):
    _inherit = 'stock.lot'

    # ===== TRACEABILITY FIELDS =====
    # Source lot - links finished goods back to raw coal
    x_source_lot_id = fields.Many2one(
        'stock.lot',
        string='Source Raw Coal Lot',
        tracking=True,
        help="The raw coal lot from which this finished product was produced."
    )
    
    # Production order that created this lot
    x_production_id = fields.Many2one(
        'mrp.production',
        string='Production Order',
        tracking=True,
        help="The manufacturing order that produced this lot."
    )
    
    # Derived lots - finished products made from this raw coal lot
    x_derived_lot_ids = fields.One2many(
        'stock.lot',
        'x_source_lot_id',
        string='Derived Finished Product Lots',
        help="Finished product lots produced from this raw coal lot."
    )
    x_derived_lot_count = fields.Integer(
        string='Derived Lots Count',
        compute='_compute_derived_lot_count'
    )
    
    # Lot type for quick filtering
    x_lot_type = fields.Selection([
        ('raw', 'Raw Coal'),
        ('reject', 'Primary Reject'),
        ('finished', 'Finished Product'),
        ('other', 'Other'),
    ], string='Lot Type', compute='_compute_lot_type', store=True)
    
    # Traceability chain display
    x_source_lot_name = fields.Char(
        related='x_source_lot_id.name',
        string='Source Lot #',
        store=True
    )
    x_source_supplier_name = fields.Char(
        related='x_source_lot_id.supplier_id.name',
        string='Source Supplier',
        store=True
    )
    x_production_name = fields.Char(
        related='x_production_id.name',
        string='Production Order #',
        store=True
    )

     # LINKED ANALYSES
    analysis_ids = fields.One2many(
        'coal.lab.analysis',
        'lot_id',
        string='Lab Analyses'
    )

    # QUALITY STATUS (Computed from Analysis)
    quality_state = fields.Selection([
        ('pending', 'Pending Analysis'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
        ('override', 'Override (Manual Pass)'),
    ], string='Quality Status', compute='_compute_quality_state', store=True, tracking=True)

    # GRANULAR QC STATES (Specific to Coal Products)
    # These track the MO-level status for the specific fractions
    x_qc_state_coarse = fields.Selection([
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Coarse QC Status', default='pending', tracking=True)

    x_qc_state_fine = fields.Selection([
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Fine QC Status', default='pending', tracking=True)

    # UI HELPER: Fraction Detection
    x_is_fine = fields.Boolean(compute='_compute_fraction_type', string='Is Fine Product')
    x_is_coarse = fields.Boolean(compute='_compute_fraction_type', string='Is Coarse Product')

    @api.depends('product_id', 'product_id.default_code', 'product_id.name')
    def _compute_fraction_type(self):
        for rec in self:
            p_code = (rec.product_id.default_code or '').upper()
            p_name = (rec.product_id.name or '').upper()
            rec.x_is_fine = 'FINE' in p_code or 'FINE' in p_name
            rec.x_is_coarse = 'COARSE' in p_code or 'COARSE' in p_name

    # LAB RESULTS CACHE (For quick lookup)
    gcv_dry = fields.Float(string='GCV Dry (kcal/kg)', digits=(10, 2), tracking=True)
    gcv_ad = fields.Float(string='GCV Air-Dry (kcal/kg)', digits=(10, 2), tracking=True)
    gcv_ar = fields.Float(string='GCV As-Received (kcal/kg)', digits=(10, 2), tracking=True)
    total_moisture_percent = fields.Float(string='Total Moisture %', digits=(10, 2))
    ash_percent = fields.Float(string='Ash %', digits=(10, 2))
    volatile_matter_percent = fields.Float(string='Volatile Matter %', digits=(10, 2))
    fixed_carbon_ad = fields.Float(string='Fixed Carbon (ad) %', digits=(10, 2))
    fixed_carbon_ar = fields.Float(string='Fixed Carbon (ar) %', digits=(10, 2))
    sulphur_percent = fields.Float(string='Sulphur %', digits=(10, 2))
    
    coa_id = fields.Many2one('coal.coa', string='Certificate of Analysis', ondelete='set null')
    
    # ORIGIN TRACEABILITY - REAL FIELD
    supplier_id = fields.Many2one('res.partner', string='Supplier', domain=[('supplier_rank', '>', 0)], tracking=True)
    
    # Computed name for display if needed
    origin_supplier_names = fields.Char(related='supplier_id.name', string='Origin Supplier Name', store=True)

    # ===== COMPUTED METHODS =====
    @api.depends('x_derived_lot_ids')
    def _compute_derived_lot_count(self):
        for record in self:
            record.x_derived_lot_count = len(record.x_derived_lot_ids)
    
    @api.depends('product_id', 'product_id.default_code')
    def _compute_lot_type(self):
        for record in self:
            code = record.product_id.default_code or ''
            if code in ['RAW-COAL', 'ROM-COAL']:
                record.x_lot_type = 'raw'
            elif 'REJECT' in code.upper():
                record.x_lot_type = 'reject'
            elif 'CLEAN' in code.upper() or 'GRADE' in code.upper():
                record.x_lot_type = 'finished'
            else:
                record.x_lot_type = 'other'
    
    # ===== SMART BUTTON ACTIONS =====
    def action_view_derived_lots(self):
        """View all finished product lots derived from this raw coal lot."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Products from {self.name}',
            'res_model': 'stock.lot',
            'view_mode': 'list,form',
            'domain': [('x_source_lot_id', '=', self.id)],
            'context': {'default_x_source_lot_id': self.id},
        }
    
    def action_view_source_lot(self):
        """Navigate to the source raw coal lot."""
        self.ensure_one()
        if self.x_source_lot_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Source Raw Coal Lot',
                'res_model': 'stock.lot',
                'view_mode': 'form',
                'res_id': self.x_source_lot_id.id,
            }
    
    def action_view_production(self):
        """Navigate to the production order that created this lot."""
        self.ensure_one()
        if self.x_production_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Production Order',
                'res_model': 'mrp.production',
                'view_mode': 'form',
                'res_id': self.x_production_id.id,
            }
    


    @api.depends('analysis_ids', 'analysis_ids.state', 'analysis_ids.result', 'analysis_ids.agreement_result', 'analysis_ids.is_override')
    def _compute_quality_state(self):
        for record in self:
            # Sync default first
            quality = 'pending'
            
            # Find the latest APPROVED analysis
            # We use search here because One2many might not be fully loaded/ordered
            latest_analysis = self.env['coal.lab.analysis'].search([
                ('lot_id', '=', record.id),
                ('state', '=', 'approved')
            ], order='analysis_date desc, id desc', limit=1)
            
            if latest_analysis:
                # Use logic from analysis to determine consistent state
                if latest_analysis.is_override:
                    quality = 'override'
                elif (latest_analysis.agreement_result and latest_analysis.agreement_result.upper() == 'PASS') or \
                     (latest_analysis.result and latest_analysis.result.upper() == 'PASS'):
                    quality = 'passed'
                else:
                    quality = 'failed'
                
                # Sync Cache Fields
                record.gcv_ar = latest_analysis.gcv_ar
                record.gcv_ad = latest_analysis.gcv_ad
                record.gcv_dry = latest_analysis.gcv_dry
                record.total_moisture_percent = latest_analysis.total_moisture_percent
                record.ash_percent = latest_analysis.ash_percent
                record.volatile_matter_percent = latest_analysis.volatile_matter_percent
                record.fixed_carbon_ad = latest_analysis.fixed_carbon_ad
                record.fixed_carbon_ar = latest_analysis.fixed_carbon_ar
                record.sulphur_percent = latest_analysis.sulphur_percent
                # record.coa_id = latest_analysis.id  # FIXED: coa_id expects coal.coa, not coal.lab.analysis. Removed to prevent integrity errors.
                pass
            
            record.quality_state = quality

    # NOTE: action_release_to_stock() has been REMOVED.
    # Stock release is now handled by coal.finished.receipt → action_release_to_stock()

    
    @api.depends('name', 'gcv_ar', 'total_moisture_percent')
    def _compute_display_name(self):
        """Show GCV and Moisture in the lot selection name for convenience."""
        for lot in self:
            name = lot.name
            if lot.gcv_ar > 0 or lot.total_moisture_percent > 0:
                name = f"{name} [GCV: {lot.gcv_ar:.0f} | TM: {lot.total_moisture_percent:.1f}%]"
            lot.display_name = name

