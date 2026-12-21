# -*- coding: utf-8 -*-
{
    'name': 'Quản lý Chi nhánh & Hồ sơ Nhân viên Cà phê',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Quản lý danh mục chi nhánh quán và mở rộng thông tin nhân sự part-time',
    'author': 'Thành viên 1 - Nhóm BTL Mã nguồn mở',
    'depends': ['cafe_hr_base'],
    'data': [
        'security/ir.model.access.csv',
        'views/branch_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
