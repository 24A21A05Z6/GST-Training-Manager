from odoo import models, fields, api
import logging
_logger = logging.getLogger(__name__)
from io import BytesIO
import base64
from odoo.exceptions import UserError
from odoo import _
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm



# --------------------
# GST Mapping & Special States
# --------------------
GST_MAPPING = {
    ('corporate', 'private'): {'gst_rate': 18, 'sac_code': '998312'},
    ('it', 'private'): {'gst_rate': 18, 'sac_code': '998313'},
    ('professional', 'private'): {'gst_rate': 18, 'sac_code': '998312'},
    ('corporate', 'government'): {'gst_rate': 0, 'sac_code': '999293'},
    ('it', 'government'): {'gst_rate': 0, 'sac_code': '999293'},
    ('professional', 'government'): {'gst_rate': 0, 'sac_code': '999293'},
}

SPECIAL_STATES = [
    'arunachal pradesh', 'assam', 'manipur', 'meghalaya',
    'mizoram', 'nagaland', 'sikkim', 'tripura',
    'himachal pradesh', 'uttarakhand'
]

# --------------------
# Training Service Model
# --------------------
class TrainingService(models.Model):
    _name = 'training.service'
    _description = 'Training & Coaching Service'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # --------------------
    # BASIC INFO
    # --------------------
    training_course_id = fields.Many2one(
        'training.course',
        string="Training Name",
        required=True,
        ondelete='restrict'
    )
    training_name = fields.Char(
        string="Training Name (Text)",
        related='training_course_id.name',
        store=True
    )
    customer_display_name = fields.Char("Customer Name", required=True)
    organization_type = fields.Selection(
        [('private', 'Private'), ('government', 'Government')],
        default='private', string="Organization Type"
    )
    email = fields.Char("Customer Email")
    email_sent = fields.Boolean("Email Sent", default=False, readonly=True)

    training_type = fields.Selection([
        ('corporate', 'Corporate Training'),
        ('it', 'IT / Software Training'),
        ('professional', 'Professional Coaching'),
        ('govt', 'Government Approved (GST Exempt)'),
        ('internal', 'Internal Training'),
    ], required=True)

    trainer_id = fields.Many2one(
        'training.company',
        string="Trainer/Provider Company",
        help="Select a company created in Training Company",
        domain=[('active', '=', True)]  # optional: only show active companies
    )

    # --------------------
    # RELATED FIELDS
    # --------------------
    trainer_state_id = fields.Many2one(
        'res.country.state',
        string="Trainer State",
        related='trainer_id.state_id',
        store=True
    )
    trainer_gstin = fields.Char("Trainer GSTIN")
    customer_state_id = fields.Many2one(
        'res.country.state',
        string="Customer State",
        required=True
    )
    interstate_supply = fields.Boolean(compute="_compute_interstate", store=True)
    provider_turnover = fields.Float(
        string="Provider Turnover",
        related='trainer_id.annual_turnover',
        store=True,
        readonly=True
    )
    # --------------------
    # FINANCIALS
    # --------------------
    fee_amount = fields.Float("Training Fee", required=True)
    gst_applicable = fields.Boolean(compute="_compute_gst", store=True)
    gst_rate = fields.Float(compute="_compute_gst", store=True)
    gst_amount = fields.Float(compute="_compute_gst", store=True)
    total_amount = fields.Float(compute="_compute_gst", store=True)
    sac_code = fields.Char(compute="_compute_gst", store=True)

    # --------------------
    # DATES & INVOICE
    # --------------------
    date = fields.Date(string="Creation Date")
    training_date = fields.Date("Training Date")
    service_date = fields.Date("Service Date")
    invoice_raised_date = fields.Date("Invoice Raised Date", default=fields.Date.context_today)
    invoice_number = fields.Char("Invoice Number", readonly=True, copy=False)

    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed')], default='draft', tracking=True)
    
    def action_done(self):
        for rec in self:
            rec.state = 'done'

    def action_invoice(self):
        for rec in self:
            rec.state = 'invoiced'

    # --------------------
    # INTER-STATE LOGIC
    # --------------------
    @api.depends('trainer_id.state_id', 'customer_state_id')
    def _compute_interstate(self):
        for rec in self:
            trainer_state = rec.trainer_id.state_id
            customer_state = rec.customer_state_id
            rec.interstate_supply = bool(trainer_state and customer_state and trainer_state != customer_state)

    # --------------------
    # GST COMPUTATION
    # --------------------
    @api.depends(
        'training_name', 'training_type', 'organization_type',
        'fee_amount', 'trainer_state_id', 'provider_turnover',
        'customer_state_id', 'interstate_supply'
    )
    def _compute_gst(self):
        for rec in self:
            # Reset
            rec.gst_applicable = False
            rec.gst_rate = 0.0
            rec.gst_amount = 0.0
            rec.total_amount = rec.fee_amount or 0.0
            rec.sac_code = False
            if not rec.fee_amount:
                continue

            # Threshold
            state_name = (rec.trainer_id.state_id.name or '').lower()
            threshold = 1000000 if state_name in SPECIAL_STATES else 2000000

            # GST allowed
            gst_allowed = rec.training_type not in ['govt', 'internal'] and (
                rec.interstate_supply or (rec.provider_turnover or 0.0) >= threshold
            )

            # Mapping key
            key = (rec.training_type, rec.organization_type)
            mapping = GST_MAPPING.get(key)

            # Apply GST if allowed
            if gst_allowed and mapping and mapping.get('gst_rate', 0) > 0:
                rec.gst_applicable = True
                rec.gst_rate = mapping['gst_rate']
                rec.sac_code = mapping.get('sac_code')
                rec.gst_amount = round(rec.fee_amount * rec.gst_rate / 100, 2)
                rec.total_amount = round(rec.fee_amount + rec.gst_amount, 2)
            else:
                rec.total_amount = rec.fee_amount

    # =========================
    # BUTTON ACTIONS
    # =========================
    def action_confirm(self):
        for rec in self:
            if not rec.invoice_number:
                rec.invoice_number = self.env['ir.sequence'].next_by_code(
                    'training.service.invoice'
                )
            rec.state = 'confirmed'
    
    def action_print_invoice(self):
        return self.env.ref(
            'gst_training_manager.action_training_invoice'
        ).report_action(self)

    def action_send_training_invoice(self):
        self.ensure_one()
    
        if not self.email:
            raise UserError(_("Customer email is missing."))

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=15*mm,
            leftMargin=15*mm,
            topMargin=15*mm,
            bottomMargin=15*mm,
        )
        styles = getSampleStyleSheet()
        elements = []

    # ================= STYLES =================
        table_style_center = ParagraphStyle(
            name="TableCenter", fontSize=9, leading=12, alignment=1,  # CENTER
            fontName="Helvetica-Bold"
        )
        table_style_right = ParagraphStyle(
            name="TableRight", fontSize=9, leading=12, alignment=2  # RIGHT
        )
        normal_style = styles["Normal"]

        # ✅ DEFINE VARIABLE FIRST (THIS WAS MISSING)
        customer_display_name = self.customer_display_name or "Customer"
        
    # ================= HEADER TABLE =================
        header_data = [
            [Paragraph(f"<b>{self.trainer_id.name or 'Training Company'}</b>", styles["Heading1"])],
        ]
        header_table = Table(header_data, colWidths=[170*mm])
        header_table.setStyle(TableStyle([
            ("ALIGN", (0,0), (-1,-1), "CENTER"),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("LEFTPADDING", (0,0), (-1,-1), 6),
            ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ]))
        
    # Collect email addresses
        email_list = list(filter(None, [
            self.email
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 6))

    # ================= GST / PAN =================
        gst_pan_lines = []
        if self.trainer_id.gst_number:
            gst_pan_lines.append(f"GSTIN: {self.trainer_id.gst_number}")
        if self.trainer_id.pan_number:
            gst_pan_lines.append(f"PAN: {self.trainer_id.pan_number}")
        if gst_pan_lines:
            elements.append(Paragraph("<br/>".join(gst_pan_lines), normal_style))
            elements.append(Spacer(1, 8))

    # ================= INVOICE DETAILS =================
        invoice_data = [
            [Paragraph("Invoice To", table_style_center), Paragraph("Invoice Details", table_style_center)],
            [
                Paragraph(
                    f"Name: {self.customer_display_name}<br/>"
                    f"State: {self.customer_state_id.name or '-'}<br/>"
                    f"Email: {self.email}", normal_style
                ),
                Paragraph(
                    f"Invoice No: {self.invoice_number or 'Draft'}<br/>"
                    f"Invoice Date: {self.invoice_raised_date}<br/>"
                    f"Training Date: {self.training_date or '-'}", normal_style
                ),
            ]
        ]
        invoice_table = Table(invoice_data, colWidths=[85*mm, 85*mm])
        invoice_table.setStyle(TableStyle([
            ("BOX", (0,0), (-1,-1), 1, colors.black),
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 6),
            ("RIGHTPADDING", (0,0), (-1,-1), 6),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ]))
        elements.append(invoice_table)
        elements.append(Spacer(1, 10))

    # ================= TRAINING TABLE =================
        training_table_data = [
            [
                Paragraph("Training", table_style_center),
                Paragraph("Type", table_style_center),
                Paragraph("Fee (Rs)", table_style_center),
                Paragraph("SAC", table_style_center),
                Paragraph("GST %", table_style_center),
                Paragraph("GST Amount", table_style_center),
                Paragraph("Total (Rs)", table_style_center),
            ],
            [
                Paragraph(self.training_course_id.name or "-", normal_style),
                Paragraph(dict(self._fields["training_type"].selection).get(self.training_type, "-"), normal_style),
                Paragraph(f"Rs {self.fee_amount:.2f}", table_style_right),
                Paragraph(self.sac_code or "-", normal_style),
                Paragraph(f"{self.gst_rate if self.gst_applicable else 0} %", normal_style),
                Paragraph(f"Rs {self.gst_amount:.2f}", table_style_right),
                Paragraph(f"Rs {self.total_amount:.2f}", table_style_right),
            ]   
        ]
        training_table = Table(training_table_data, colWidths=[38*mm, 25*mm, 25*mm, 25*mm, 20*mm, 25*mm, 30*mm], repeatRows=1)
        training_table.setStyle(TableStyle([
            ("GRID", (0,0), (-1,-1), 0.5, colors.black),
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#2E86C1")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("LEFTPADDING", (0,0), (-1,-1), 4),
            ("RIGHTPADDING", (0,0), (-1,-1), 4),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("ALIGN", (2,1), (-1,-1), "RIGHT"),
        ]))
        elements.append(training_table)
        elements.append(Spacer(1, 10))

    # ================= TOTAL =================
        total_data = [
            [Paragraph("GST Amount", normal_style), Paragraph(f"Rs {self.gst_amount:.2f}", table_style_right)],
            [Paragraph("Total Amount", normal_style), Paragraph(f"Rs {self.total_amount:.2f}", table_style_right)],
        ]
        total_table = Table(total_data, colWidths=[120,50])
        total_table.setStyle(TableStyle([
            ("GRID", (0,0), (-1,-1), 0.5, colors.black),
            ("BACKGROUND", (1,1), (-1,1), colors.lightgrey),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("ALIGN", (1,0), (-1,-1), "RIGHT"),
            ("LEFTPADDING", (0,0), (-1,-1), 4),
            ("RIGHTPADDING", (0,0), (-1,-1), 4),
            ("TOPPADDING", (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ]))
        elements.append(total_table)
        elements.append(Spacer(1, 15))

    # ================= SIGNATURE =================
        elements.append(Paragraph(
            "<br/><br/>_________________________<br/>Authorized Signatory",
            normal_style
        ))

    # ================= BUILD PDF =================
        doc.build(elements)
        pdf_data = buffer.getvalue()
        buffer.close()

    # ================= ATTACHMENT =================
        attachment = self.env["ir.attachment"].sudo().create({
            "name": f"Training_Invoice_{self.customer_display_name}.pdf",
            "datas": base64.b64encode(pdf_data),
            "res_model": self._name,
            "res_id": self.id,
            "mimetype": "application/pdf",
        })

    # ================= SEND EMAIL =================
        mail = self.env["mail.mail"].sudo().create({
            "subject": f"Training Invoice - {self.customer_display_name}",
            "email_to": self.email,
            "body_html": """
                <p>Dear Customer,</p>
                <p>Please find attached your training invoice.</p>
                <p>Regards,<br/>Training Team</p>
            """,
            "attachment_ids": [(4, attachment.id)],
        })
        mail.send()
        self.email_sent = True
        return True