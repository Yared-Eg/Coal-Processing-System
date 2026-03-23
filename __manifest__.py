# -*- coding: utf-8 -*-
{
    'name': 'Coal Operations Community',
    'version': '19.0.1.4.0',
    'category': 'Manufacturing',
    'summary': 'Coal Washing System (Community Edition)',
    'description': """
Coal Washing Management System - Community Edition
==================================================
Complete Coal Beneficiation ERP for ET Mineral Development S.C.

Features:
- Raw coal intake with gate pass & weighbridge integration
- Quality specifications on Purchase & Sale Orders
- Auto vendor bill creation on GRN quality approval
- Quality Control Points (QCPs) at intake, production, dispatch
- Manufacturing Orders with full routing (Crushing → Washing → Screening)
- Bills of Materials with by-products (clean coal + rejects)
- Secondary processing for Grade B recovery from rejects
- Lab analysis and Certificate of Analysis (COA)
- Lot/Serial traceability throughout
- Analytic accounts for cost tracking

Does NOT require Odoo Enterprise.
    """,
    'author': 'ET Mineral Development S.C.',
    'website': 'https://www.etmineral.et',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'stock',
        'purchase',
        'sale_management',
        'mrp',
        'contacts',
        'uom',
        'account',
        'analytic',
        'mail',
    ],
    'assets': {
        'web.assets_backend': [
            'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js',
        ],
    },
    'data': [
        # Security
        'security/coal_washing_security.xml',
        'security/ir.model.access.csv',
        
        'data/coal_company_data.xml',
        # Sequences
        'data/coal_sequence_data.xml',
        
        # Master Data - Products & Locations
        'data/coal_products_data.xml',
        'data/coal_locations_data.xml',
        
        # Manufacturing - Work Centers only (BoMs managed via Odoo UI)
        'data/coal_workcenters_data.xml',
        
        # Secondary Processing & Scrap
        'data/coal_secondary_data.xml',
        'data/coal_scrap_data.xml',
        
        # Operation Types
        'data/coal_operation_types_data.xml',
        
        # Partners & Users
        'data/coal_partners_data.xml',
        'data/coal_users_data.xml',
        'data/coal_purchase_data.xml',
        
        # Quality Specifications & QCPs
        'data/coal_quality_specs_data.xml',
        'data/coal_qcp_data.xml',
        
        # Analytic Accounts for Costing
        'data/coal_analytic_data.xml',
        'data/coal_taxes_data.xml',
        
        # Automation
        'data/coal_automation_data.xml',
        
        # Menu & Reports
        'views/coal_report_templates.xml',
        
        # Views - Coal Operations
        'views/coal_sample_views.xml',
        'views/coal_lab_analysis_views.xml',
        'views/coal_coa_views.xml',
        'views/coal_gate_pass_views.xml',
        'views/coal_weighbridge_views.xml',
        'views/coal_quality_views.xml',
        'views/product_product_views.xml',
        'views/res_config_settings_views.xml',
        'views/inventory_fix_views.xml',
        
        # Views - Stock & MRP
        'views/stock_picking_views.xml',
        'views/stock_lot_views.xml',
        'views/mrp_production_views.xml',
        
        # Views - Purchase & Sale with Quality Specs
        'views/coal_purchase_views.xml',
        'views/coal_sale_views.xml',
        
        # Menu
        'views/menu_views.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
