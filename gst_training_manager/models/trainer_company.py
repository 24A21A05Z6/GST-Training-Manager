from odoo import models, fields, api, tools
from odoo.exceptions import ValidationError
import re

# ---------------------------------------------------------
# SPECIAL CATEGORY STATES (₹10 Lakhs Threshold)
# ---------------------------------------------------------
SPECIAL_GST_STATES = [
    'arunachal pradesh', 'assam', 'manipur', 'meghalaya',
    'mizoram', 'nagaland', 'sikkim', 'tripura',
    'himachal pradesh', 'uttarakhand'
]


class TrainingCompany(models.Model):
    _name = "training.company"
    _description = "Training / Skill Provider Company"
    _rec_name = "name"
    _order = "name"

    # ---------------------------------------------------------
    # BASIC INFO
    # ---------------------------------------------------------
    name = fields.Char(string="Company Name", required=True, index=True)
    is_government = fields.Boolean(
        string="Government / PSU / Govt-funded",
        help="Enable if this is a government or government-funded organization"
    )

    training_type = fields.Selection([
        ('exempt', 'Exempt Educational Training'),
        ('taxable', 'Commercial / Skill Training')
    ], string="Training Type", required=True, default='taxable')

    active = fields.Boolean(default=True)

    # ---------------------------------------------------------
    # CONTACT INFO
    # ---------------------------------------------------------
    phone = fields.Char(string="Phone", index=True)
    email = fields.Char(string="Email")
    website = fields.Char(string="Website")
    logo = fields.Image(string="Logo", max_width=128, max_height=128)

    # ---------------------------------------------------------
    # ADDRESS
    # ---------------------------------------------------------
    street = fields.Char()
    street2 = fields.Char()
    city = fields.Char()
    zip = fields.Char()

    state_id = fields.Many2one('res.country.state', string="State")
    country_id = fields.Many2one(
        'res.country',
        string="Country",
        default=lambda self: self.env.ref('base.in')
    )

    # ---------------------------------------------------------
    # GST & TURNOVER
    # ---------------------------------------------------------
    annual_turnover = fields.Float(
        string="Annual Turnover (₹)",
        help="Annual turnover in INR"
    )

    gst_threshold = fields.Float(
        string="GST Threshold (₹)",
        compute="_compute_gst_threshold",
        store=True
    )

    gst_exempt = fields.Boolean(
        string="GST Exempt",
        compute="_compute_gst_exempt",
        store=True
    )

    gst_required = fields.Boolean(
        string="GST Required",
        compute="_compute_gst_required",
        store=True
    )

    gst_number = fields.Char(string="GST Number", index=True)
    pan_number = fields.Char(string="PAN Number", index=True)

    # ---------------------------------------------------------
    # COMPUTE METHODS
    # ---------------------------------------------------------
    @api.depends('state_id')
    def _compute_gst_threshold(self):
        for rec in self:
            state_name = (rec.state_id.name or '').lower()
            if state_name in SPECIAL_GST_STATES:
                rec.gst_threshold = 1000000  # ₹10 Lakhs
            else:
                rec.gst_threshold = 2000000  # ₹20 Lakhs

    @api.depends('training_type')
    def _compute_gst_exempt(self):
        for rec in self:
            rec.gst_exempt = rec.training_type == 'exempt'

    @api.depends('annual_turnover', 'gst_threshold', 'gst_exempt')
    def _compute_gst_required(self):
        for rec in self:
            rec.gst_required = False
            if not rec.gst_exempt and rec.annual_turnover > rec.gst_threshold:
                rec.gst_required = True

    # ---------------------------------------------------------
    # WARNINGS
    # ---------------------------------------------------------
    @api.onchange('annual_turnover', 'gst_exempt')
    def _onchange_gst_warning(self):
        if self.gst_required and not self.gst_number:
            return {
                'warning': {
                    'title': 'GST Registration Mandatory',
                    'message': (
                        'This entity provides taxable training services and has '
                        'exceeded the GST threshold. GST registration is mandatory.'
                    )
                }
            }

    # ---------------------------------------------------------
    # HARD VALIDATION (SAVE BLOCK)
    # ---------------------------------------------------------
    @api.constrains('gst_required', 'gst_number')
    def _check_gst_mandatory(self):
        for rec in self:
            if rec.gst_required and not rec.gst_number:
                raise ValidationError(
                    'GST Number is mandatory because the turnover exceeds the GST threshold.'
                )

    @api.constrains('gst_number')
    def _check_gst_format(self):
        gst_pattern = r'^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$'
        for rec in self:
            if rec.gst_number and not re.match(gst_pattern, rec.gst_number):
                raise ValidationError(
                    "Invalid GST Number format.\nExample: 22AAAAA0000A1Z5"
                )

    # ---------------------------------------------------------
    # SQL CONSTRAINTS
    # ---------------------------------------------------------
    _sql_constraints = [
        ('gst_unique', 'unique(gst_number)', 'GST Number must be unique.'),
        ('pan_unique', 'unique(pan_number)', 'PAN Number must be unique.')
    ]

    # ---------------------------------------------------------
    # FAST SEARCH INDEXES
    # ---------------------------------------------------------
    def init(self):
        tools.create_index(self.env.cr, 'training_company_name_idx', self._table, ['name'])
        tools.create_index(self.env.cr, 'training_company_gst_idx', self._table, ['gst_number'])
        tools.create_index(self.env.cr, 'training_company_pan_idx', self._table, ['pan_number'])
        tools.create_index(self.env.cr, 'training_company_phone_idx', self._table, ['phone'])

    # ---------------------------------------------------------
    # SEARCH ONLY BY COMPANY NAME
    # ---------------------------------------------------------
    @api.model
    def name_search(self, name='', domain=None, operator='ilike', limit=100):
        domain = domain or []
        if name:
            domain = [('name', operator, name)] + domain
        return super().name_search(name, domain, operator, limit)





