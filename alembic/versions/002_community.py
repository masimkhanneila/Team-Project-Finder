"""Profiles, roles, invitations and bookmarks."""
from alembic import op
import sqlalchemy as sa
revision = "002_community"
down_revision = "001_initial"
branch_labels = None
depends_on = None

def upgrade():
    for name, size in [("skills",250),("bio",500),("preferred_role",80)]:
        op.add_column("users", sa.Column(name, sa.String(size), nullable=False, server_default=""))
    op.add_column("users", sa.Column("available", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("projects", sa.Column("roles", sa.String(500), nullable=False, server_default=""))
    op.add_column("applications", sa.Column("role", sa.String(80), nullable=False, server_default=""))
    op.add_column("applications", sa.Column("invited", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table("saved_projects", sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True), sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True))

def downgrade():
    op.drop_table("saved_projects")
    for table, names in [("applications", ["invited","role"]),("projects",["roles"]),("users",["available","preferred_role","bio","skills"])]:
        for name in names: op.drop_column(table,name)
