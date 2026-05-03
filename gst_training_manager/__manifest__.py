{
    "name": "GST Training Manager - India",
    "version": "19.0.1.0.0",
    "summary": "GST management for training and coaching services in India",
    "description": """
GST Training Manager is an Odoo module designed for training institutes,
coaching centers, and corporate trainers to manage courses, participants,
and invoicing with full Indian GST compliance.

Key Features:
- Automatic GST calculation for training services
- GST exemption handling for eligible training programs
- Training and coaching service management
- GST-compliant invoice generation (PDF)
- Company-level GST configuration and validation
- Public website page for training selection
""",
    "category": "Accounting",
    "author": "Ketharaju Divya",
    "website": "https://www.odoo.com/app/gst-training-manager",
    "depends": [
        "base",
        "mail",
        "website"
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/training_course_rules.xml",
        "data/training_invoice_sequence.xml",
        "views/training_actions.xml",
        "views/training_menu.xml",
        "views/training_service_view.xml",
        "views/trainer_company_view.xml",
        "reports/training_invoice_template.xml",
        "reports/training_invoice_report.xml",
        
    ],
    "assets": {},
    "images": [
        "static/description/menu_gst_training_manager.png",
        "static/description/training_services_list.png",
        "static/description/training_service_form.png",
        "static/description/training_companies_list.png",
        "static/description/training_company_form.png",
        "static/description/gst_exempt_training_invoice.png",
        "static/description/gst_taxable_training_invoice.png",
        "static/description/gst_validation_error.png"
    ],
    "application": True,
    "installable": True,
    "license": "LGPL-3",
}



