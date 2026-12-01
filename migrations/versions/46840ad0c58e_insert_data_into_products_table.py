"""Insert data into products table

Revision ID: 46840ad0c58e
Revises: e90ad3c28398
Create Date: 2026-12-01 16:46:20.440528

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '46840ad0c58e'
down_revision = 'e90ad3c28398'
branch_labels = None
depends_on = None


categories_table = sa.table(
    'categories',
    sa.column('id', sa.Integer),
    sa.column('name', sa.String(40)),
)

products_table = sa.table(
    'products',
    sa.column('name', sa.String(100)),
    sa.column('price', sa.Float),
    sa.column('active', sa.Boolean),
    sa.column('category_id', sa.Integer),
)


def upgrade():
    category_names = ['Electronics', 'Books', 'Clothing']
    op.bulk_insert(
        categories_table,
        [{'name': name} for name in category_names],
    )

    connection = op.get_bind()
    category_ids = dict(
        connection.execute(
            sa.select(categories_table.c.name, categories_table.c.id).where(
                categories_table.c.name.in_(category_names)
            )
        ).all()
    )

    op.bulk_insert(
        products_table,
        [
            {
                'name': 'Laptop',
                'price': 1200.0,
                'active': True,
                'category_id': category_ids['Electronics'],
            },
            {
                'name': 'Smartphone LG',
                'price': 800.0,
                'active': True,
                'category_id': category_ids['Electronics'],
            },
            {
                'name': 'Novel',
                'price': 20.0,
                'active': True,
                'category_id': category_ids['Books'],
            },
            {
                'name': 'T-Shirt',
                'price': 25.0,
                'active': False,
                'category_id': category_ids['Clothing'],
            },
        ],
    )


def downgrade():
    op.execute(
        sa.text(
            "DELETE FROM products "
            "WHERE name IN ('Laptop', 'Smartphone LG', 'Novel', 'T-Shirt')"
        )
    )
    op.execute(
        sa.text(
            "DELETE FROM categories "
            "WHERE name IN ('Electronics', 'Books', 'Clothing') "
            "AND id NOT IN ("
            "    SELECT category_id FROM products WHERE category_id IS NOT NULL"
            ")"
        )
    )
