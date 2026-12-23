
"""sync user table schema"""

from alembic import op
import sqlalchemy as sa

revision = 'b7dc1e707182'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Create email verification tokens table
    op.create_table(
        'email_verification_tokens',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_index(
        'ix_email_verification_tokens_token_hash',
        'email_verification_tokens',
        ['token_hash'],
        unique=True
    )
    op.create_index(
        'ix_email_verification_tokens_user_id',
        'email_verification_tokens',
        ['user_id'],
        unique=False
    )

    # Add columns with temporary server defaults.
    # Existing users will receive APPROVED and TRUE.
    op.add_column(
        'users',
        sa.Column(
            'status',
            sa.String(length=20),
            nullable=False,
            server_default='APPROVED'
        )
    )

    op.add_column(
        'users',
        sa.Column(
            'email_verified',
            sa.Boolean(),
            nullable=False,
            server_default=sa.true()
        )
    )

    # Remove temporary defaults after existing rows are populated.
    op.alter_column(
        'users',
        'status',
        existing_type=sa.String(length=20),
        server_default=None
    )

    op.alter_column(
        'users',
        'email_verified',
        existing_type=sa.Boolean(),
        server_default=None
    )

    # Match the User model: role_id is nullable.
    op.alter_column(
        'users',
        'role_id',
        existing_type=sa.Integer(),
        nullable=True
    )

    op.create_index(
        'ix_users_status',
        'users',
        ['status'],
        unique=False
    )


def downgrade():
    op.drop_index('ix_users_status', table_name='users')

    op.drop_column('users', 'email_verified')
    op.drop_column('users', 'status')

    op.drop_index(
        'ix_email_verification_tokens_user_id',
        table_name='email_verification_tokens'
    )
    op.drop_index(
        'ix_email_verification_tokens_token_hash',
        table_name='email_verification_tokens'
    )

    op.drop_table('email_verification_tokens')
