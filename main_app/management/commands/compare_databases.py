"""
Django management command to analyze and compare database structures.

Usage:
    python manage.py compare_databases --output analysis.json
    python manage.py compare_databases --output analysis.json --sample-records 5
    python manage.py compare_databases --output analysis.json --exclude-system-tables
"""

import json
from datetime import datetime
from django.core.management.base import BaseCommand
from django.apps import apps
from django.db import connection
from django.conf import settings


class Command(BaseCommand):
    help = 'Analyze database structure and export to JSON for comparison'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            default='db_analysis.json',
            help='Output JSON file path (default: db_analysis.json)',
        )
        parser.add_argument(
            '--sample-records',
            type=int,
            default=3,
            help='Number of sample records to include per table (default: 3)',
        )
        parser.add_argument(
            '--exclude-system-tables',
            action='store_true',
            help='Exclude Django system tables (auth_*, django_*, etc.)',
        )
        parser.add_argument(
            '--include-all-tables',
            action='store_true',
            help='Include all database tables, not just Django models',
        )

    def handle(self, *args, **options):
        output_file = options['output']
        sample_count = options['sample_records']
        exclude_system = options['exclude_system_tables']
        include_all = options['include_all_tables']

        self.stdout.write(self.style.SUCCESS('Starting database analysis...'))

        # Database info
        db_info = self.get_database_info()

        # Get all models
        if include_all:
            tables = self.get_all_tables(exclude_system)
        else:
            tables = self.get_django_model_tables(exclude_system)

        # Analyze each table
        analyzed_tables = []
        for table_info in tables:
            analyzed = self.analyze_table(
                table_info['name'],
                table_info.get('model'),
                sample_count
            )
            if analyzed:
                analyzed_tables.append(analyzed)

        # Create output structure
        output_data = {
            'database_info': db_info,
            'analysis_timestamp': datetime.now().isoformat(),
            'tables': analyzed_tables,
            'summary': {
                'total_tables': len(analyzed_tables),
                'total_records': sum(t['record_count'] for t in analyzed_tables),
            }
        }

        # Write to file
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False, default=str)

        self.stdout.write(
            self.style.SUCCESS(
                f'\n✓ Analysis complete!'
                f'\n  - Tables analyzed: {len(analyzed_tables)}'
                f'\n  - Total records: {output_data["summary"]["total_records"]}'
                f'\n  - Output file: {output_file}'
            )
        )

        # Print summary to console
        self.print_summary(analyzed_tables)

    def get_database_info(self):
        """Get database connection information."""
        db_settings = settings.DATABASES['default']
        return {
            'engine': db_settings['ENGINE'].split('.')[-1],
            'name': db_settings.get('NAME', 'N/A'),
            'host': db_settings.get('HOST', 'N/A'),
            'port': db_settings.get('PORT', 'N/A'),
            'user': db_settings.get('USER', 'N/A'),
        }

    def get_django_model_tables(self, exclude_system=False):
        """Get all Django model tables."""
        tables = []
        for model in apps.get_models():
            table_name = model._meta.db_table
            app_label = model._meta.app_label

            # Skip system tables if requested
            if exclude_system and (
                table_name.startswith('auth_') or
                table_name.startswith('django_') or
                table_name.startswith('admin_')
            ):
                continue

            tables.append({
                'name': table_name,
                'app': app_label,
                'model': model,
            })

        return sorted(tables, key=lambda x: x['name'])

    def get_all_tables(self, exclude_system=False):
        """Get all tables from database (including non-Django tables)."""
        with connection.cursor() as cursor:
            if connection.vendor == 'postgresql':
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name
                """)
            elif connection.vendor == 'sqlite':
                cursor.execute("""
                    SELECT name 
                    FROM sqlite_master 
                    WHERE type='table'
                    ORDER BY name
                """)
            else:
                # Fallback for other databases
                cursor.execute("SHOW TABLES")
                return []

            tables = []
            for row in cursor.fetchall():
                table_name = row[0]
                
                # Skip system tables if requested
                if exclude_system and (
                    table_name.startswith('auth_') or
                    table_name.startswith('django_') or
                    table_name.startswith('admin_') or
                    table_name == 'sqlite_sequence'
                ):
                    continue

                # Try to find corresponding Django model
                model = None
                for app_model in apps.get_models():
                    if app_model._meta.db_table == table_name:
                        model = app_model
                        break

                tables.append({
                    'name': table_name,
                    'app': model._meta.app_label if model else 'unknown',
                    'model': model,
                })

            return tables

    def analyze_table(self, table_name, model=None, sample_count=3):
        """Analyze a single table and return its structure and data."""
        try:
            with connection.cursor() as cursor:
                # Get record count
                cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
                record_count = cursor.fetchone()[0]

                # Get column information
                columns = self.get_table_columns(table_name, model)

                # Get sample records
                sample_records = []
                if record_count > 0 and sample_count > 0:
                    sample_records = self.get_sample_records(
                        table_name, model, sample_count
                    )

                return {
                    'name': table_name,
                    'app': model._meta.app_label if model else 'unknown',
                    'model_name': model.__name__ if model else None,
                    'record_count': record_count,
                    'columns': columns,
                    'sample_records': sample_records,
                }

        except Exception as e:
            self.stdout.write(
                self.style.WARNING(
                    f'⚠ Could not analyze table {table_name}: {str(e)}'
                )
            )
            return None

    def get_table_columns(self, table_name, model=None):
        """Get column information for a table."""
        columns = []

        if model:
            # Use Django model metadata
            for field in model._meta.get_fields():
                if hasattr(field, 'column'):
                    field_info = {
                        'name': field.column,
                        'type': field.__class__.__name__,
                        'null': field.null if hasattr(field, 'null') else None,
                        'blank': field.blank if hasattr(field, 'blank') else None,
                        'unique': field.unique if hasattr(field, 'unique') else False,
                        'primary_key': field.primary_key if hasattr(field, 'primary_key') else False,
                    }

                    # Add field-specific attributes
                    if hasattr(field, 'max_length') and field.max_length:
                        field_info['max_length'] = field.max_length
                    if hasattr(field, 'default') and field.default is not None:
                        field_info['default'] = str(field.default)

                    columns.append(field_info)
        else:
            # Fallback: query database schema directly
            with connection.cursor() as cursor:
                if connection.vendor == 'postgresql':
                    cursor.execute("""
                        SELECT 
                            column_name,
                            data_type,
                            is_nullable,
                            column_default
                        FROM information_schema.columns
                        WHERE table_name = %s
                        ORDER BY ordinal_position
                    """, [table_name])
                    for row in cursor.fetchall():
                        columns.append({
                            'name': row[0],
                            'type': row[1],
                            'null': row[2] == 'YES',
                            'default': row[3],
                        })
                elif connection.vendor == 'sqlite':
                    cursor.execute(f'PRAGMA table_info("{table_name}")')
                    for row in cursor.fetchall():
                        columns.append({
                            'name': row[1],
                            'type': row[2],
                            'null': row[3] == 0,
                            'default': row[4],
                        })

        return columns

    def get_sample_records(self, table_name, model, limit=3):
        """Get sample records from a table."""
        sample_records = []
        
        try:
            with connection.cursor() as cursor:
                cursor.execute(f'SELECT * FROM "{table_name}" LIMIT {limit}')
                columns = [col[0] for col in cursor.description]
                
                for row in cursor.fetchall():
                    record = {}
                    for i, value in enumerate(row):
                        col_name = columns[i]
                        
                        # Mask sensitive fields
                        if self.is_sensitive_field(col_name):
                            record[col_name] = '***MASKED***'
                        else:
                            # Convert to JSON-serializable format
                            if isinstance(value, datetime):
                                record[col_name] = value.isoformat()
                            elif hasattr(value, '__str__'):
                                record[col_name] = str(value)
                            else:
                                record[col_name] = value
                    
                    sample_records.append(record)

        except Exception as e:
            self.stdout.write(
                self.style.WARNING(
                    f'⚠ Could not get samples from {table_name}: {str(e)}'
                )
            )

        return sample_records

    def is_sensitive_field(self, field_name):
        """Check if a field name suggests sensitive data."""
        sensitive_keywords = [
            'password', 'secret', 'token', 'key', 'api_key',
            'auth', 'credential', 'private', 'ssn', 'credit_card'
        ]
        field_lower = field_name.lower()
        return any(keyword in field_lower for keyword in sensitive_keywords)

    def print_summary(self, tables):
        """Print a summary to console."""
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('DATABASE ANALYSIS SUMMARY'))
        self.stdout.write('='*60)
        
        for table in tables:
            self.stdout.write(
                f"\n📊 {table['name']}"
                f"\n   Records: {table['record_count']}"
                f"\n   Columns: {len(table['columns'])}"
            )

