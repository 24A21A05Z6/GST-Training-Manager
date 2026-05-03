# GST Training Manager

## Description

**GST Training Manager** is an Odoo module designed for training institutes and coaching centers to manage courses, participants, and invoicing with full **Indian GST compliance**. The module ensures that GST rules are applied correctly while keeping training operations simple and organized.

This app is ideal for:

* Training institutes
* Coaching centers
* Corporate training providers
* Educational service providers under GST
* Organizations conducting internal trainings for employees (in-house / internal capability development programs)
---

## Core Features

### 1. Training Company & GST Setup

* Configure training company details
* Capture annual turnover
* Enable or disable GST exemption
* GST number format validation
* Automatic restriction when GST is mandatory but GST number is missing

---

### 2. Course Management

* Create and manage training courses
* Courses are **visible to all users** of the application
* Users can **create a new course** if it is not available in the list

---

### 3. Participant Management

* Add and manage trainees or employees
* Link participants to courses
* Maintain participant records for reporting and invoicing

---

### 4. GST Calculation & Invoicing

* Automatic GST calculation based on configuration
* Clear GST breakup on invoices
* Ensures GST compliance as per Indian regulations
* Supports both intra-state and inter-state GST transactions
---

### 5. Reports

* Course-wise reports
* Participant enrollment reports
* GST summary reports

---

## Application Workflow

1. Configure Training Company with GST details
2. Create or select Courses
3. Add Participants
4. Generate Invoices with GST
5. Review Reports

---

## Technical Information

* Platform: Odoo (Custom Module)
* Language: Python
* Views: XML
* Database: PostgreSQL

---

## Installation Steps

1. Copy the module into the Odoo `addons` directory
2. Restart the Odoo server
3. Go to Apps → Update Apps List
4. Install **GST Training Manager**

---

## Usage Notes

* All users can access the shared course list
* New courses can be created directly if required
* GST validation is enforced based on company configuration

---

## Author

**Ketharaju Divya**

---

## License

This module is licensed under the GNU Lesser General Public License v3 (LGPL-3).
