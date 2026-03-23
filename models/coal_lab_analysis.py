import logging
import traceback
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class CoalLabAnalysis(models.Model):
    _name = 'coal.lab.analysis'
    _description = 'Coal Laboratory Analysis'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'analysis_date desc, id desc'

    # ===== IDENTIFICATION =====
    name = fields.Char(
        string='Analysis Code',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'New',
        tracking=True
    )
    
    # ===== LINKS =====
    lot_id = fields.Many2one(
        'stock.lot',
        string='Coal Lot',
        tracking=True,
        help="Linked Stock Lot (optional for Composite/Shipment samples)"
    )
    
    sample_id = fields.Many2one(
        'coal.sample',
        string='Sample',
        required=True,
        tracking=True
    )

    picking_id = fields.Many2one(
        related='sample_id.picking_id',
        string='Transfer/Receipt',
        store=True,
        readonly=True
    )
    

    def action_view_picking(self):
        self.ensure_one()
        if self.picking_id:
            return {
                'name': 'Transfer',
                'view_mode': 'form',
                'res_model': 'stock.picking',
                'res_id': self.picking_id.id,
                'type': 'ir.actions.act_window',
            }
    
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        store=True,
        readonly=False
    )
    
    # ===== CATEGORY (from Sample) =====
    analysis_category = fields.Selection([
        ('raw_coal', 'Raw Coal (Incoming)'),
        ('production', 'Production (Washed)'),
        ('dispatch', 'Dispatch (Outgoing)'),
    ], string='Analysis Category', compute='_compute_analysis_category', store=True, tracking=True)
    
    # ===== TEST SELECTION =====
    test_type = fields.Selection([
        ('moisture', 'Moisture'),
        ('gcv', 'Gross Calorific Value (GCV)'),
        ('ash', 'Ash'),
        ('volatile_matter', 'Volatile Matter'),
        ('fixed_carbon', 'Fixed Carbon'),
        ('sulphur', 'Sulphur'),
        ('complete', 'Complete Analysis'),
    ], string='Test Type', required=True, tracking=True, default='moisture')
    
    analysis_date = fields.Date(
        string='Analysis Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True
    )
    
    analyst_id = fields.Many2one(
        'res.users',
        string='Analyst',
        required=True,
        default=lambda self: self.env.user,
        tracking=True
    )
    
    # ===== MOISTURE TEST FIELDS =====
    w1_air_before = fields.Float(string='Air Weight Before (g)', digits=(10, 4))
    w2_air_after = fields.Float(string='Air Weight After (g)', digits=(10, 4))
    w3_oven_before = fields.Float(string='Oven Weight Before (g)', digits=(10, 4))
    w4_oven_after = fields.Float(string='Oven Weight After (g)', digits=(10, 4))
    
    adl_percent = fields.Float(string='Air Dry Loss %', compute='_compute_moisture', store=True, digits=(10, 2))
    rm_percent = fields.Float(string='Residual Moisture (R) %', compute='_compute_moisture', store=True, digits=(10, 2))
    total_moisture_percent = fields.Float(string='Total Moisture (M) %', compute='_compute_moisture', store=True, digits=(10, 2))
    
    # ===== ASH TEST FIELDS (A, B, C for Calculation) =====
    capsule_with_ash = fields.Float(string='Weight of capsule + ash residue (A)', digits=(10, 4), help="Weight after burning")
    capsule_empty = fields.Float(string='Weight of empty capsule + cover (B)', digits=(10, 4))
    sample_weight_ash = fields.Float(string='Weight of analysis sample (C)', digits=(10, 4))
    
    ash_percent = fields.Float(string='Ash %', compute='_compute_ash', store=True, digits=(10, 2))
    
    # ===== VOLATILE MATTER FIELDS (A, B, C Method) =====
    crucible_dry_a = fields.Float(string='Weight of empty crucible + cover (A)', digits=(10, 4))
    sample_plus_crucible_b = fields.Float(string='Weight of crucible + sample + cover (B)', digits=(10, 4), help="Before heating")
    residue_plus_crucible_c = fields.Float(string='Weight of crucible + residue + cover (C)', digits=(10, 4), help="After heating")
    
    sample_weight_vm = fields.Float(string='Sample Weight (g)', compute='_compute_vm', store=True, digits=(10, 4))
    mass_loss_percent = fields.Float(string='Total Weight Loss (%)', compute='_compute_vm', store=True, digits=(10, 2))
    volatile_matter_percent = fields.Float(string='Volatile Matter (%) (Dry Basis)', compute='_compute_vm', store=True, digits=(10, 2))
    
    # ===== FIXED CARBON & GCV FIELDS =====
    gcv_input = fields.Float(string='GCV Reading (Bomb)', digits=(10, 2))
    gcv_determination_basis = fields.Selection([
        ('dry', 'Dry Basis (d)'),
        ('ad', 'Air-Dried Basis (ad)')
    ], string='Input Basis', default='dry', required=True, help="Basis of the Bomb Calorimeter result")
    
    fixed_carbon_ad = fields.Float(string='Fixed Carbon (ad) %', compute='_compute_fixed_carbon', store=True, digits=(10, 2))
    fixed_carbon_ar = fields.Float(string='Fixed Carbon (ar) %', compute='_compute_fixed_carbon', store=True, digits=(10, 2))
    
    # Calorific Validation: Ensures GCV is treated as AR for Final Result
    gcv_dry = fields.Float(string='GCV Dry Basis (d)', compute='_compute_gcv', store=True, digits=(10, 2))
    gcv_ad = fields.Float(string='GCV Air-Dried Basis (ad)', compute='_compute_gcv', store=True, digits=(10, 2))
    gcv_ar = fields.Float(string='GCV As-Received Basis (ar)', compute='_compute_gcv', store=True, digits=(10, 2))
    
    # ===== SULPHUR TEST FIELDS =====
    sulphur_weight_before = fields.Float(string='Weight Before S Test (g)', digits=(10, 4))
    sulphur_weight_after = fields.Float(string='Weight After S Test (g)', digits=(10, 4))
    sulphur_percent = fields.Float(string='Sulphur %', digits=(10, 2))
    
    # ===== QUALITY LIMITS (INTERNAL STANDARDS) =====
    min_gcv = fields.Float(string='Int. Min GCV', compute='_compute_synced_specs', store=True, readonly=False)
    max_moisture = fields.Float(string='Int. Max Moisture %', compute='_compute_synced_specs', store=True, readonly=False)
    max_ash = fields.Float(string='Int. Max Ash %', compute='_compute_synced_specs', store=True, readonly=False)
    max_vm = fields.Float(string='Int. Max VM %', compute='_compute_synced_specs', store=True, readonly=False)
    max_sulphur = fields.Float(string='Int. Max Sulphur %', compute='_compute_synced_specs', store=True, readonly=False)

    # ===== QUALITY LIMITS (AGREEMENT/CONTRACT STANDARDS) =====
    agreement_min_gcv = fields.Float(string='Agr. Min GCV', compute='_compute_agreement_specs', store=True)
    agreement_max_moisture = fields.Float(string='Agr. Max Moisture %', compute='_compute_agreement_specs', store=True)
    agreement_max_ash = fields.Float(string='Agr. Max Ash %', compute='_compute_agreement_specs', store=True)
    agreement_max_vm = fields.Float(string='Agr. Max VM %', compute='_compute_agreement_specs', store=True)
    agreement_max_sulphur = fields.Float(string='Agr. Max Sulphur %', compute='_compute_agreement_specs', store=True)
    
    # ===== RESULT =====
    result = fields.Selection([
        ('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')
    ], string='Internal Result', compute='_compute_result', store=True, tracking=True, compute_sudo=True)
    
    agreement_result = fields.Selection([
        ('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')
    ], string='Agreement Result', compute='_compute_result', store=True, tracking=True, compute_sudo=True)

    is_gcv_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='GCV Status', compute='_compute_result', store=True)
    is_moisture_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Moisture Status', compute='_compute_result', store=True)
    is_ash_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Ash Status', compute='_compute_result', store=True)
    is_vm_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='VM Status', compute='_compute_result', store=True)
    is_sulphur_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Sulphur Status', compute='_compute_result', store=True)

    is_gcv_agr_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='GCV (Agr)', compute='_compute_result', store=True)
    is_moisture_agr_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Moisture (Agr)', compute='_compute_result', store=True)
    is_ash_agr_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Ash (Agr)', compute='_compute_result', store=True)
    is_vm_agr_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='VM (Agr)', compute='_compute_result', store=True)
    is_sulphur_agr_pass = fields.Selection([('PENDING', 'PENDING'), ('PASS', 'PASS'), ('FAIL', 'FAIL')], string='Sulphur (Agr)', compute='_compute_result', store=True)

    analysis_summary_html = fields.Html(string='Analysis Summary Table', compute='_compute_summary_html')
    
    # ===== APPROVAL WORKFLOW =====
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', tracking=True)
    
    approved_by = fields.Many2one('res.users', string='Approved By', readonly=True)
    approved_date = fields.Datetime(string='Approved Date', readonly=True)
    
    # ===== OVERRIDE FIELDS =====
    is_override = fields.Boolean(string='Override Applied', default=False)
    override_reason = fields.Text(string='Override Reason')
    override_by = fields.Many2one('res.users', string='Override By', readonly=True)
    override_date = fields.Datetime(string='Override Date', readonly=True)
    
    notes = fields.Text(string='Notes / Remarks')
    
    # ===== COMPUTE METHODS =====
    @api.depends('sample_id', 'sample_id.sample_category')
    def _compute_analysis_category(self):
        for rec in self:
            rec.analysis_category = rec.sample_id.sample_category if rec.sample_id else False
    
    @api.onchange('lot_id')
    def _onchange_lot(self):
        if self.lot_id and not self.product_id:
            self.product_id = self.lot_id.product_id
        return {}

    @api.depends('w1_air_before', 'w2_air_after', 'w3_oven_before', 'w4_oven_after')
    def _compute_moisture(self):
        for rec in self:
            if rec.w1_air_before and rec.w1_air_before > 0:
                rec.adl_percent = ((rec.w1_air_before - rec.w2_air_after) / rec.w1_air_before) * 100
            else:
                rec.adl_percent = 0
            
            if rec.w3_oven_before and rec.w3_oven_before > 0:
                rec.rm_percent = ((rec.w3_oven_before - rec.w4_oven_after) / rec.w3_oven_before) * 100
            else:
                rec.rm_percent = 0
            
            rec.total_moisture_percent = rec.adl_percent + rec.rm_percent * (1 - rec.adl_percent / 100)
    
    @api.depends('capsule_empty', 'capsule_with_ash', 'sample_weight_ash')
    def _compute_ash(self):
        for rec in self:
            if rec.sample_weight_ash and rec.sample_weight_ash > 0:
                ash_weight = rec.capsule_with_ash - rec.capsule_empty
                rec.ash_percent = (ash_weight / rec.sample_weight_ash) * 100
            else:
                rec.ash_percent = 0
    
    @api.depends('crucible_dry_a', 'sample_plus_crucible_b', 'residue_plus_crucible_c', 'rm_percent')
    def _compute_vm(self):
        for rec in self:
            rec.sample_weight_vm = rec.sample_plus_crucible_b - rec.crucible_dry_a if rec.sample_plus_crucible_b else 0
            if rec.sample_weight_vm and rec.sample_weight_vm > 0 and rec.residue_plus_crucible_c:
                weight_loss = rec.sample_plus_crucible_b - rec.residue_plus_crucible_c
                rec.mass_loss_percent = (weight_loss / rec.sample_weight_vm) * 100
            else:
                rec.mass_loss_percent = 0
            rec.volatile_matter_percent = rec.mass_loss_percent - rec.rm_percent
    
    @api.depends('total_moisture_percent', 'rm_percent', 'ash_percent', 'volatile_matter_percent')
    def _compute_fixed_carbon(self):
        for rec in self:
            rec.fixed_carbon_ad = 100 - (rec.ash_percent + rec.volatile_matter_percent + rec.rm_percent)
            rec.fixed_carbon_ar = 100 - (rec.ash_percent + rec.volatile_matter_percent + rec.total_moisture_percent)
    
    @api.onchange('gcv_input', 'gcv_determination_basis', 'total_moisture_percent', 'rm_percent')
    @api.depends('gcv_input', 'gcv_determination_basis', 'total_moisture_percent', 'rm_percent', 'adl_percent')
    def _compute_gcv(self):
        for rec in self:
            if rec.gcv_input:
                rm = rec.rm_percent or 0
                tm = rec.total_moisture_percent or 0
                basis = rec.gcv_determination_basis or 'dry'
                if basis == 'dry':
                    d_base = rec.gcv_input
                else:
                    d_base = rec.gcv_input * 100 / (100 - rm) if rm < 100 else 0
                ad_base = d_base * (100 - rm) / 100
                ar_base = ad_base * (100 - tm) / 100
                rec.gcv_dry = d_base
                rec.gcv_ad = ad_base
                rec.gcv_ar = ar_base
            else:
                rec.gcv_dry = rec.gcv_ad = rec.gcv_ar = 0

    @api.depends('product_id', 'sample_id.sample_type', 'sample_id.gate_pass_id', 'sample_id.picking_id')
    def _compute_agreement_specs(self):
        for rec in self:
            rec.agreement_min_gcv = rec.agreement_max_moisture = rec.agreement_max_ash = rec.agreement_max_vm = rec.agreement_max_sulphur = 0
            if not rec.product_id: continue
            purchase_order = False
            if rec.sample_id.gate_pass_id and rec.sample_id.gate_pass_id.purchase_id:
                purchase_order = rec.sample_id.gate_pass_id.purchase_id
            if not purchase_order and rec.sample_id.picking_id:
                purchase_order = rec.sample_id.picking_id.purchase_id
            if not purchase_order and rec.lot_id:
                move_line = self.env['stock.move.line'].search([('lot_id', '=', rec.lot_id.id), ('picking_id.purchase_id', '!=', False)], limit=1)
                if move_line: purchase_order = move_line.picking_id.purchase_id
            if purchase_order:
                rec.agreement_min_gcv = purchase_order.gcv_rejection_limit or purchase_order.gcv_base or 0
                rec.agreement_max_moisture = purchase_order.moisture_reject_limit or purchase_order.moisture_typical or 0
                rec.agreement_max_ash = purchase_order.ash_reject_limit or purchase_order.ash_typical or 0
                rec.agreement_max_vm = purchase_order.volatile_max or 0
                rec.agreement_max_sulphur = purchase_order.sulfur_max or 0

    @api.depends('agreement_min_gcv', 'agreement_max_moisture', 'agreement_max_ash', 'agreement_max_vm', 'agreement_max_sulphur', 'product_id', 'analysis_category', 'sample_id')
    def _compute_synced_specs(self):
        for rec in self:
            # Detect category robustly (even if compute hasn't finished storing)
            category = rec.analysis_category or (rec.sample_id.sample_category if rec.sample_id else False)
            
            # 1. Base Defaults
            min_gcv = 2800; max_moisture = 14.0; max_ash = 39.0; max_vm = 29.0; max_sulphur = 2.0
            
            # 2. Hardcoded Grade Logic (Secondary Fallback)
            if category == 'production' and rec.product_id:
                code = (rec.product_id.default_code or '').upper()
                name = (rec.product_id.product_tmpl_id.name or '').upper()
                if any(x in code or x in name for x in ['GRADE-A', 'GRADE A', 'GRADE 1', 'GRADE-1']):
                    min_gcv = 5500; max_ash = 20.0; max_moisture = 16.0; max_vm = 40.0; max_sulphur = 1.0
                elif any(x in code or x in name for x in ['GRADE-B', 'GRADE B', 'GRADE 2', 'GRADE-2']):
                    min_gcv = 3500; max_ash = 20.0; max_moisture = 16.0; max_vm = 40.0; max_sulphur = 1.0

            # 3. Master Data Lookup (Primary Source) - Check coal.quality.spec
            if rec.product_id:
                tmpl = rec.product_id.product_tmpl_id
                specs = self.env['coal.quality.spec'].search([('product_id', '=', tmpl.id)])
                for spec in specs:
                    if spec.parameter == 'gcv' and spec.min_value > 0:
                        min_gcv = spec.min_value
                    elif spec.parameter == 'ash' and spec.max_value > 0:
                        max_ash = spec.max_value
                    elif spec.parameter == 'moisture' and spec.max_value > 0:
                        max_moisture = spec.max_value
                    elif spec.parameter == 'volatile' and spec.max_value > 0:
                        max_vm = spec.max_value
                    elif spec.parameter == 'sulfur' and spec.max_value > 0:
                        max_sulphur = spec.max_value

            # 4. Final Assignment
            if category == 'production':
                rec.min_gcv = min_gcv
                rec.max_moisture = max_moisture
                rec.max_ash = max_ash
                rec.max_vm = max_vm
                rec.max_sulphur = max_sulphur
            else:
                # Raw Coal / Dispatch: Use Agreement Specs if provided, else use Master Data/Defaults
                rec.min_gcv = rec.agreement_min_gcv if rec.agreement_min_gcv > 0 else min_gcv
                rec.max_moisture = rec.agreement_max_moisture if rec.agreement_max_moisture > 0 else max_moisture
                rec.max_ash = rec.agreement_max_ash if rec.agreement_max_ash > 0 else max_ash
                rec.max_vm = rec.agreement_max_vm if rec.agreement_max_vm > 0 else max_vm
                rec.max_sulphur = rec.agreement_max_sulphur if rec.agreement_max_sulphur > 0 else max_sulphur

    @api.depends('total_moisture_percent', 'ash_percent', 'volatile_matter_percent', 'sulphur_percent', 'gcv_ar',
                 'min_gcv', 'max_moisture', 'max_ash', 'max_vm', 'max_sulphur',
                 'agreement_min_gcv', 'agreement_max_moisture', 'agreement_max_ash', 'agreement_max_vm', 'agreement_max_sulphur')
    def _compute_result(self):
        for rec in self:
            eval_results = []
            eval_agr_results = []
            if rec.total_moisture_percent > 0:
                m_pass = rec.total_moisture_percent <= rec.max_moisture
                ma_pass = rec.total_moisture_percent <= rec.agreement_max_moisture if rec.agreement_max_moisture > 0 else True
                rec.is_moisture_pass = 'PASS' if m_pass else 'FAIL'
                rec.is_moisture_agr_pass = 'PASS' if ma_pass else 'FAIL'
                eval_results.append(m_pass); eval_agr_results.append(ma_pass)
            if rec.gcv_ar > 0:
                g_pass = rec.gcv_ar >= rec.min_gcv
                ga_pass = rec.gcv_ar >= rec.agreement_min_gcv if rec.agreement_min_gcv > 0 else True
                rec.is_gcv_pass = 'PASS' if g_pass else 'FAIL'
                rec.is_gcv_agr_pass = 'PASS' if ga_pass else 'FAIL'
                eval_results.append(g_pass); eval_agr_results.append(ga_pass)
            if rec.ash_percent > 0:
                a_pass = rec.ash_percent <= rec.max_ash
                aa_pass = rec.ash_percent <= rec.agreement_max_ash if rec.agreement_max_ash > 0 else True
                rec.is_ash_pass = 'PASS' if a_pass else 'FAIL'
                rec.is_ash_agr_pass = 'PASS' if aa_pass else 'FAIL'
                eval_results.append(a_pass); eval_agr_results.append(aa_pass)
            if rec.volatile_matter_percent > 0:
                v_pass = rec.volatile_matter_percent <= rec.max_vm
                rec.is_vm_pass = rec.is_vm_agr_pass = 'PASS' if v_pass else 'FAIL'
                eval_results.append(v_pass); eval_agr_results.append(v_pass)
            if rec.sulphur_percent > 0:
                s_pass = rec.sulphur_percent <= rec.max_sulphur
                rec.is_sulphur_pass = rec.is_sulphur_agr_pass = 'PASS' if s_pass else 'FAIL'
                eval_results.append(s_pass); eval_agr_results.append(s_pass)
            if eval_results:
                rec.result = 'PASS' if all(eval_results) else 'FAIL'
                rec.agreement_result = 'PASS' if all(eval_agr_results) else 'FAIL'
            else:
                rec.result = rec.agreement_result = 'PENDING'

    @api.model
    def action_force_recompute_all(self):
        """Utility to force recompute existing records after a code change"""
        records = self.search([])
        records._compute_synced_specs()
        records._compute_result()
        return True

    @api.depends('total_moisture_percent', 'ash_percent', 'volatile_matter_percent', 'fixed_carbon_ar', 'gcv_ar', 'sulphur_percent',
                 'is_moisture_pass', 'is_ash_pass', 'is_vm_pass', 'is_gcv_pass', 'is_sulphur_pass',
                 'is_moisture_agr_pass', 'is_ash_agr_pass', 'is_vm_agr_pass', 'is_gcv_agr_pass', 'is_sulphur_agr_pass',
                 'min_gcv', 'max_moisture', 'max_ash', 'max_vm', 'max_sulphur',
                 'agreement_min_gcv', 'agreement_max_moisture', 'agreement_max_ash', 'agreement_max_vm', 'agreement_max_sulphur',
                 'test_type', 'product_id', 'analysis_category')
    def _compute_summary_html(self):
        for rec in self:
            if not rec.test_type:
                rec.analysis_summary_html = '<div style="padding: 15px; text-align: center; color: #757575; font-style: italic;">Select a test type to view the scorecard.</div>'
                continue

            # Shared Status Helper (with Emojis)
            def get_status_html(status):
                if status == 'PASS': return '<span style="color: #2E7D32; font-weight: 700;">🟢 PASS</span>'
                if status == 'FAIL': return '<span style="color: #C62828; font-weight: 700;">🔴 FAIL</span>'
                return '<span style="color: #757575; font-weight: 500;">⚪ PENDING</span>'

            # CASE 1: PRODUCTION COAL (4 Columns including Limits)
            if rec.analysis_category == 'production':
                def get_row_html_prod(name, value, limit_val, std_status, units='%', is_min=False):
                    limit_display = f"{'≥' if is_min else '≤'} {limit_val:.2f}" if limit_val > 0 else "-"
                    return f'''
                        <tr style="border-bottom: 1px solid #E0E0E0;">
                            <td style="padding: 6px 8px; font-weight: 600;">{name}</td>
                            <td style="padding: 6px 8px; text-align: right; font-weight: 700;">{value:.2f} {units}</td>
                            <td style="padding: 6px 8px; text-align: center; color: #455A64;">{limit_display}</td>
                            <td style="padding: 6px 8px; text-align: center;">{get_status_html(std_status)}</td>
                        </tr>
                    '''

                html = f'''
                    <div style="border-radius: 4px; overflow: hidden; border: 1px solid #E0E0E0;">
                        <table style="width: 100%; min-width: 500px; border-collapse: collapse; font-family: sans-serif; font-size: 12px; background: #FAFAFA;">
                            <thead>
                                <tr style="background: #263238; color: white;">
                                    <th style="padding: 8px; text-align: left;">Parameter</th>
                                    <th style="padding: 8px; text-align: right;">Result</th>
                                    <th style="padding: 8px; text-align: center;">Grade 1 Limit</th>
                                    <th style="padding: 8px; text-align: center;">Grade 1 Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {get_row_html_prod("Total Moisture (M) %", rec.total_moisture_percent, rec.max_moisture, rec.is_moisture_pass)}
                                {get_row_html_prod("Ash %", rec.ash_percent, rec.max_ash, rec.is_ash_pass)}
                                {get_row_html_prod("Volatile Matter (%) (Dry)", rec.volatile_matter_percent, rec.max_vm, rec.is_vm_pass)}
                                {get_row_html_prod("Fixed Carbon (%) (ar)", rec.fixed_carbon_ar, 0, "PASS")}
                                {get_row_html_prod("Total Sulphur (S) %", rec.sulphur_percent, rec.max_sulphur, rec.is_sulphur_pass)}
                                {get_row_html_prod("GCV (As-Received)", rec.gcv_ar, rec.min_gcv, rec.is_gcv_pass, units="kcal/kg", is_min=True)}
                            </tbody>
                        </table>
                    </div>
                '''
                rec.analysis_summary_html = html

            # CASE 2: RAW COAL & DISPATCH (4 Columns)
            else:
                def get_row_html_raw(name, value, std_status, agr_status, units='%'):
                    return f'''
                        <tr style="border-bottom: 1px solid #E0E0E0;">
                            <td style="padding: 6px 8px; font-weight: 600;">{name}</td>
                            <td style="padding: 6px 8px; text-align: right; font-weight: 700;">{value:.2f} {units}</td>
                            <td style="padding: 6px 8px; text-align: center;">{get_status_html(std_status)}</td>
                            <td style="padding: 6px 8px; text-align: center;">{get_status_html(agr_status)}</td>
                        </tr>
                    '''

                html = f'''
                    <div style="border-radius: 4px; overflow: hidden; border: 1px solid #E0E0E0;">
                        <table style="width: 100%; min-width: 600px; border-collapse: collapse; font-family: sans-serif; font-size: 12px; background: #FAFAFA;">
                            <thead>
                                <tr style="background: #263238; color: white;">
                                    <th style="padding: 8px; text-align: left;">Parameter</th>
                                    <th style="padding: 8px; text-align: right;">Result</th>
                                    <th style="padding: 8px; text-align: center;">Standard Status</th>
                                    <th style="padding: 8px; text-align: center;">Agreement Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {get_row_html_raw("Total Moisture (M) %", rec.total_moisture_percent, rec.is_moisture_pass, rec.is_moisture_agr_pass)}
                                {get_row_html_raw("Ash %", rec.ash_percent, rec.is_ash_pass, rec.is_ash_agr_pass)}
                                {get_row_html_raw("Volatile Matter (%) (Dry)", rec.volatile_matter_percent, rec.is_vm_pass, rec.is_vm_agr_pass)}
                                {get_row_html_raw("Fixed Carbon (%) (ar)", rec.fixed_carbon_ar, "PASS", "PASS")}
                                {get_row_html_raw("Total Sulphur (S) %", rec.sulphur_percent, rec.is_sulphur_pass, rec.is_sulphur_agr_pass)}
                                {get_row_html_raw("GCV (As-Received)", rec.gcv_ar, rec.is_gcv_pass, rec.is_gcv_agr_pass, units="kcal/kg")}
                            </tbody>
                        </table>
                    </div>
                '''
                rec.analysis_summary_html = html

    @api.constrains('test_type', 'rm_percent', 'ash_percent', 'volatile_matter_percent')
    def _check_prerequisites(self):
        for rec in self:
            if rec.test_type in ['gcv', 'volatile_matter'] and rec.rm_percent <= 0:
                raise ValidationError("Residual Moisture is required first.")
            if rec.test_type == 'fixed_carbon' and (rec.ash_percent <= 0 or rec.volatile_matter_percent <= 0 or rec.rm_percent <= 0):
                raise ValidationError("Fixed Carbon calculation requires Ash, VM, and RM first.")
    
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if 'test_type' in fields_list: res['test_type'] = 'moisture'
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('coal.lab.analysis') or 'New'
        return super().create(vals_list)
    
    def action_submit(self):
        for rec in self:
            if rec.total_moisture_percent <= 0 or rec.gcv_ar <= 0:
                raise ValidationError("Moisture and GCV Analysis must be complete before submitting.")
        self.write({'state': 'submitted'})
    
    
    def action_reject(self):
        for rec in self:
            if not (self.env.user.has_group('coal_operations_community.group_coal_qa_officer') or self.env.user.has_group('coal_operations_community.group_coal_qa_manager') or self.env.user.has_group('base.group_system')):
                 raise ValidationError("Unauthorized rejection.")
            rec.write({'state': 'rejected'})
            if rec.lot_id: rec.lot_id.write({'quality_state': 'failed'})
    
    def action_override(self):
        for rec in self:
            if not self.env.user.has_group('coal_operations_community.group_coal_qa_manager'):
                raise ValidationError("Manager only.")
            if not rec.override_reason: raise ValidationError("Reason required.")
            rec.write({'state': 'approved', 'is_override': True, 'override_by': self.env.user.id, 'override_date': fields.Datetime.now(), 'approved_by': self.env.user.id, 'approved_date': fields.Datetime.now()})
            # 1. Update Inventory Lot
            if rec.lot_id: 
                lot_vals = {'quality_state': 'override'}
                
                # Granular lock based on sample type
                is_coarse = rec.sample_id.sample_type == 'clean_coarse'
                is_fine = rec.sample_id.sample_type == 'clean_fine'
                
                # Check product name/code if sample_type is generic 'washed_product'
                if rec.sample_id.sample_type == 'washed_product' and rec.product_id:
                    p_code = (rec.product_id.default_code or '').upper()
                    p_name = (rec.product_id.name or '').upper()
                    is_coarse = 'COARSE' in p_code or 'COARSE' in p_name
                    is_fine = 'FINE' in p_code or 'FINE' in p_name

                if is_coarse:
                    lot_vals['x_qc_state_coarse'] = 'passed'
                if is_fine:
                    lot_vals['x_qc_state_fine'] = 'passed'

                rec.lot_id.write(lot_vals)
                rec.lot_id.message_post(
                    body=f"⚠ <b>Quality Override Applied:</b> Lot status forced to <b>OVERRIDE</b> by {self.env.user.name}. Reason: {rec.override_reason}",
                    message_type='notification'
                )
            
            # 2. Sync Manufacturing Status
            if rec.sample_id and rec.sample_id.mo_id:
                # Override counts as Pass
                update_vals = {'x_qc_state': 'passed'}
                
                # Granular unlock based on sample type
                is_coarse = rec.sample_id.sample_type == 'clean_coarse'
                is_fine = rec.sample_id.sample_type == 'clean_fine'
                
                # Check product name/code if sample_type is generic 'washed_product'
                if rec.sample_id.sample_type == 'washed_product' and rec.product_id:
                    p_code = (rec.product_id.default_code or '').upper()
                    p_name = (rec.product_id.name or '').upper()
                    is_coarse = 'COARSE' in p_code or 'COARSE' in p_name
                    is_fine = 'FINE' in p_code or 'FINE' in p_name

                if is_coarse:
                    update_vals['x_qc_state_coarse'] = 'passed'
                if is_fine:
                    update_vals['x_qc_state_fine'] = 'passed'

                rec.sample_id.mo_id.write(update_vals)
                
                rec.sample_id.mo_id.message_post(
                    body=f"⚠ <b>Quality Overridden:</b> Production quality status updated to <b>PASSED</b> by {self.env.user.name} for {rec.product_id.name}.<br/>Reason: {rec.override_reason}<br/>Weighbridge entry unlocked for this product.",
                    message_type='notification'
                )
                
                # Trigger Weighbridge alert
                _logger.info("Manager Override Applied for %s. Product %s is now available for weighbridge entry.", rec.name, rec.product_id.name)


    def action_approve(self):
        """Approve the lab analysis and sync quality status across Lot and MO."""
        for rec in self:
            if rec.state != 'submitted':
                raise UserError(_("Analysis must be submitted before it can be approved."))
            
            if not (self.env.user.has_group('coal_operations_community.group_coal_qa_officer') or 
                    self.env.user.has_group('coal_operations_community.group_coal_qa_manager') or 
                    self.env.user.has_group('base.group_system')):
                 raise ValidationError(_("Only QA Officers, Managers, or Administrators can approve."))

            # 1. Update Analysis Metadata
            rec.write({
                'state': 'approved', 
                'approved_by': self.env.user.id, 
                'approved_date': fields.Datetime.now()
            })
            if rec.sample_id:
                rec.sample_id.action_mark_analysed()

            # 2. Update Lot Status (Inventory Notification)
            if rec.lot_id:
                eff = 'passed' if (rec.agreement_result == 'PASS' or rec.result == 'PASS') else 'failed'
                lot_vals = {
                    'quality_state': eff, 
                    'gcv_ar': rec.gcv_ar, 
                    'gcv_ad': rec.gcv_ad, 
                    'gcv_dry': rec.gcv_dry, 
                    'total_moisture_percent': rec.total_moisture_percent, 
                    'ash_percent': rec.ash_percent, 
                    'volatile_matter_percent': rec.volatile_matter_percent, 
                    'fixed_carbon_ad': rec.fixed_carbon_ad, 
                    'fixed_carbon_ar': rec.fixed_carbon_ar, 
                    'sulphur_percent': rec.sulphur_percent
                }
                
                # Granular lock based on sample type
                is_coarse = rec.sample_id.sample_type == 'clean_coarse'
                is_fine = rec.sample_id.sample_type == 'clean_fine'
                if rec.sample_id.sample_type == 'washed_product' and rec.product_id:
                    p_code = (rec.product_id.default_code or '').upper()
                    p_name = (rec.product_id.name or '').upper()
                    is_coarse = 'COARSE' in p_code or 'COARSE' in p_name
                    is_fine = 'FINE' in p_code or 'FINE' in p_name

                if is_coarse: lot_vals['x_qc_state_coarse'] = eff
                if is_fine: lot_vals['x_qc_state_fine'] = eff

                rec.lot_id.write(lot_vals)
                rec.lot_id.message_post(
                    body=f"🔬 <b>Lab Analysis {rec.name} Approved:</b> Status updated to <b>{eff.upper()}</b>.",
                    message_type='notification'
                )
            
            # 3. Sync MO QC Status (Manufacturing Notification)
            mo_status = None
            if rec.sample_id and rec.sample_id.mo_id:
                # Agreement Result or Internal Result PASS counts as PASSED for the MO
                mo_status = 'passed' if (rec.agreement_result == 'PASS' or rec.result == 'PASS') else 'failed'
                update_vals = {'x_qc_state': mo_status}
                
                is_coarse = rec.sample_id.sample_type == 'clean_coarse'
                is_fine = rec.sample_id.sample_type == 'clean_fine'
                if rec.sample_id.sample_type == 'washed_product' and rec.product_id:
                    p_code = (rec.product_id.default_code or '').upper()
                    p_name = (rec.product_id.name or '').upper()
                    is_coarse = 'COARSE' in p_code or 'COARSE' in p_name
                    is_fine = 'FINE' in p_code or 'FINE' in p_name

                if is_coarse: update_vals['x_qc_state_coarse'] = mo_status
                if is_fine: update_vals['x_qc_state_fine'] = mo_status
                
                rec.sample_id.mo_id.write(update_vals)
                rec.sample_id.mo_id.message_post(
                    body=f"🔬 <b>Lab Analysis {rec.name} Approved:</b> Quality status updated to <b>{mo_status.upper()}</b> for {rec.product_id.name}. Weighbridge entry unlocked.",
                    message_type='notification'
                )

                # 4. Finalize Weighbridge Access
                if mo_status == 'passed':
                    _logger.info(f"Lab Analysis {rec.name} approved for {rec.product_id.name}. Unlocking finalization.")

            # 5. Notify Picking (Incoming)
            if rec.sample_id and rec.sample_id.picking_id:
                 rec.sample_id.picking_id.message_post(
                    body=f"🔬 <b>Lab Analysis {rec.name} Approved:</b> Incoming quality check completed.",
                    message_type='notification'
                 )

            # 6. Release Stock (Raw Coal)
            if rec.analysis_category == 'raw_coal' and (rec.agreement_result == 'PASS' or rec.result == 'PASS' or rec.is_override):
                rec._action_auto_release_stock()

            # 7. Auto-create COA for Dispatch (Outgoing)
            if rec.analysis_category == 'dispatch' and (rec.agreement_result == 'PASS' or rec.result == 'PASS' or rec.is_override):
                rec._action_auto_create_coa()

        if len(self) == 1 and self.picking_id:
            return self.action_view_picking()
            
        if len(self) == 1 and self.sample_id and self.sample_id.mo_id:
            # Automatically create a fresh Weighbridge Record for this specific lab analysis
            existing_wb = self.env['coal.weighbridge'].create({
                'production_id': self.sample_id.mo_id.id,
            })
            self.sample_id.mo_id.message_post(body=f"✅ <b>Weighbridge Record</b> auto-created for {self.product_id.name}.")

            # Ensure ONLY the product from THIS lab analysis is added to the weighbridge ticket
            if self.product_id:
                p_code = (self.product_id.default_code or '').upper()
                p_name = (self.product_id.name or '').upper()
                if 'COARSE' in p_code or 'COARSE' in p_name:
                    ptype = 'coarse'
                elif 'FINE' in p_code or 'FINE' in p_name:
                    ptype = 'fine'
                elif 'REJECT' in p_code or 'REJECT' in p_name:
                    ptype = 'reject'
                else:
                    ptype = 'other'

                self.env['coal.weighbridge.line'].create({
                    'weighbridge_id': existing_wb.id,
                    'product_id': self.product_id.id,
                    'product_type': ptype,
                })

            action = {
                'name': _('Weighbridge Entry'),
                'type': 'ir.actions.act_window',
                'res_model': 'coal.weighbridge',
                'view_mode': 'form',
                'target': 'current',
                'res_id': existing_wb.id,
                'context': {
                    'default_production_id': self.sample_id.mo_id.id,
                },
            }
            return action
        return True

    def action_reset_draft(self):
        self.write({'state': 'draft'})

    @api.model
    def _action_auto_create_coa(self):
        """
        Auto-creates a Certificate of Analysis (COA) for Dispatch pickings.
        """
        for rec in self:
            if not rec.sample_id or not rec.sample_id.picking_id:
                continue
                
            picking = rec.sample_id.picking_id
            
            # Check for existing COA
            existing_coa = self.env['coal.coa'].search([
                ('picking_id', '=', picking.id),
                ('state', '!=', 'rejected')
            ], limit=1)
            
            if existing_coa:
                # Update existing if draft
                if existing_coa.state == 'draft':
                    existing_coa.write({
                        'analysis_id': rec.id,
                        'sample_id': rec.sample_id.id,
                    })
                continue
                
            # Create new COA
            coa = self.env['coal.coa'].create({
                'sample_id': rec.sample_id.id,
                'analysis_id': rec.id,
                'picking_id': picking.id,
                'lot_id': rec.lot_id.id if rec.lot_id else False,
                'sale_order_id': picking.sale_id.id if picking.sale_id else False,
                'customer_id': picking.partner_id.id if picking.partner_id else False,
                'product_id': rec.product_id.id,
            })
            
            # Link to picking
            picking.write({'coa_id': coa.id})
            
            rec.message_post(body=f"✅ <b>Certificate of Analysis (COA)</b> auto-created for delivery {picking.name}.")
            picking.message_post(body=f"✅ <b>Certificate of Analysis (COA)</b> auto-created and linked.")

    def _action_auto_release_stock(self):
        """
        Moves coal from 'Raw Coal (Under QC)' to 'Raw Coal Stock' (Ready for use)
        triggered automatically when analysis passes.
        """
        for rec in self:
            if not rec.lot_id:
                continue

            # 1. Identify Locations
            qc_loc = self.env.ref('coal_operations_community.location_raw_qc', raise_if_not_found=False)
            if not qc_loc:
                 qc_loc = self.env['stock.location'].search([('name', '=', 'Raw Coal (Under QC)')], limit=1)
            
            # TARGET: Main WH/Stock
            target_loc = self.env.ref('stock.stock_location_stock')
            
            if not qc_loc or not target_loc:
                _logger.warning("Quality Release failed: Locations not found (%s -> %s)", qc_loc, target_loc)
                continue

            # 2. Check if there is stock to move in the QC location
            quants = self.env['stock.quant'].search([
                ('lot_id', '=', rec.lot_id.id),
                ('location_id', 'child_of', qc_loc.id),
                ('quantity', '>', 0)
            ])
            
            if not quants:
                _logger.info("Quality Release: No stock found in %s for lot %s", qc_loc.name, rec.lot_id.name)
                continue

            qty_to_move = sum(quants.mapped('quantity'))

            # 3. Create Internal Transfer
            picking_type = self.env['stock.picking.type'].search([
                ('code', '=', 'internal'),
                ('company_id', '=', rec.env.company.id)
            ], limit=1)

            picking = self.env['stock.picking'].create({
                'picking_type_id': picking_type.id,
                'location_id': qc_loc.id,
                'location_dest_id': target_loc.id,
                'origin': f"Release: {rec.name}",
            })

            _logger.info("CREATING STOCK MOVE WITH VALS: %s", {
                'product_id': rec.product_id.id,
                'product_uom': rec.product_id.uom_id.id,
                'product_uom_qty': qty_to_move,
                'quantity': qty_to_move,
                'location_id': qc_loc.id,
                'location_dest_id': target_loc.id,
                'picking_id': picking.id,
                'picked': True,
            })
            move = self.env['stock.move'].create({
                'description_picking': f"Quality Release: {rec.lot_id.name}",
                'product_id': rec.product_id.id,
                'product_uom': rec.product_id.uom_id.id,
                'product_uom_qty': qty_to_move,
                'quantity': qty_to_move,
                'location_id': qc_loc.id,
                'location_dest_id': target_loc.id,
                'picking_id': picking.id,
                'picked': True,
            })

            # Create move line with Lot
            self.env['stock.move.line'].create({
                'picking_id': picking.id,
                'move_id': move.id,
                'product_id': rec.product_id.id,
                'product_uom_id': rec.product_id.uom_id.id,
                'location_id': qc_loc.id,
                'location_dest_id': target_loc.id,
                'lot_id': rec.lot_id.id,
                'quantity': qty_to_move,
                'picked': True,
            })

            # 4. Validate Automatically
            try:
                picking.button_validate()
                
                # Feedback on references
                msg = f"🚚 <b>Quality Release Successful:</b> {qty_to_move} MT moved from <b>{qc_loc.name}</b> to <b>{target_loc.name}</b>."
                rec.message_post(body=msg)
                rec.lot_id.message_post(body=msg)
                if rec.picking_id:
                    rec.picking_id.message_post(body=msg)
                
            except Exception as e:
                _logger.error("Failed to auto-validate Quality Release: %s", str(e))
                rec.message_post(body=f"⚠️ <b>Quality Release Failed:</b> Could not auto-validate internal transfer. {str(e)}")

        return True
