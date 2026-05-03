from odoo import models, fields, api


class TrainingCourse(models.Model):
    _name = 'training.course'
    _description = 'Training Course'
    _order = 'name'

    # =========================
    # FIELDS
    # =========================
    name = fields.Char(
        string="Course Name",
        required=True,
        index=True
    )

    active = fields.Boolean(default=True)

    description = fields.Text(string="Description")

    category = fields.Char(string="Category")

    # =========================
    # DISPLAY NAME
    # =========================
    def name_get(self):
        return [(rec.id, rec.name or "Unnamed Course") for rec in self]

    # =========================
    # ODOO 19 SAFE name_search
    # =========================
    @api.model
    def name_search(
        self,
        name='',
        args=None,
        operator='ilike',
        limit=50,
        domain=None
    ):
        args = args or []
        domain = domain or []

        search_domain = domain + args

        if name:
            search_domain += [
                ('name', operator, name),
                ('active', '=', True)
            ]

        records = self.search(search_domain, limit=limit)
        return records.name_get()


