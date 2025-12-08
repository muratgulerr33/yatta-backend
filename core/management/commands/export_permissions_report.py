"""
Django management command to export DRF permissions report with Mermaid diagram.
"""

import re
import json
import inspect
import traceback
import os
from django.core.management.base import BaseCommand
from django.urls import get_resolver, URLPattern, URLResolver
from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.settings import api_settings
from rest_framework.permissions import AllowAny, IsAuthenticated
import importlib

PERMISSION_ROLE_MAP = {
    "core.permissions.IsAdmin": ["role:admin"],
    "core.permissions.IsPartner": ["role:partner"],
    "core.permissions.IsMember": ["role:member"],
    "rest_framework.permissions.IsAuthenticated": ["role:any_authenticated"],
    "rest_framework.permissions.AllowAny": ["role:anonymous"],
}

ROLES = [
    {"id": "role:admin", "label": "Role: admin"},
    {"id": "role:partner", "label": "Role: partner"},
    {"id": "role:member", "label": "Role: member"},
    {"id": "role:integration", "label": "Role: integration"},
    {"id": "role:any_authenticated", "label": "Any authenticated user"},
    {"id": "role:anonymous", "label": "Anonymous user"},
]


def slugify_id(text):
    text = re.sub(r'[^\w\s-]', '_', text)
    text = re.sub(r'[-\s]+', '_', text)
    return text.lower().strip('_')


def normalize_url_pattern(pattern_str):
    pattern_str = pattern_str.replace('^', '').replace('$', '')
    pattern_str = re.sub(r'/+', '/', pattern_str)
    if not pattern_str.startswith('/'):
        pattern_str = '/' + pattern_str
    if pattern_str.endswith('/') and len(pattern_str) > 1:
        pattern_str = pattern_str.rstrip('/')
    return pattern_str


def collect_endpoints(resolver, prefix=''):
    endpoints = []
    # resolver bir URLResolver ise url_patterns attribute'unu kullan, liste ise direkt kullan
    if hasattr(resolver, 'url_patterns'):
        patterns = resolver.url_patterns
    else:
        patterns = resolver
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            new_prefix = prefix + str(pattern.pattern)
            endpoints.extend(collect_endpoints(pattern, new_prefix))
        elif isinstance(pattern, URLPattern):
            callback = pattern.callback
            view_class = None
            view_path = None
            
            if hasattr(callback, 'cls'):
                view_class = callback.cls
                view_path = f"{view_class.__module__}.{view_class.__name__}"
                url_pattern = normalize_url_pattern(prefix + str(pattern.pattern))
                
                if hasattr(callback, 'actions') and callback.actions:
                    for http_method, action_name in callback.actions.items():
                        endpoint_id = slugify_id(f"ep:{url_pattern}:{action_name}:{http_method}")
                        endpoints.append({
                            "id": endpoint_id,
                            "url_pattern": url_pattern,
                            "http_method": http_method.upper(),
                            "action": action_name,
                            "view_class": view_path,
                            "view_instance": view_class,
                            "permissions": [],
                            "warnings": [],
                        })
                else:
                    pattern_str = str(pattern.pattern)
                    if '{' in pattern_str or '<' in pattern_str:
                        for method, action in [('GET', 'retrieve'), ('PUT', 'update'), 
                                               ('PATCH', 'partial_update'), ('DELETE', 'destroy')]:
                            endpoint_id = slugify_id(f"ep:{url_pattern}:{action}:{method}")
                            endpoints.append({
                                "id": endpoint_id,
                                "url_pattern": url_pattern,
                                "http_method": method,
                                "action": action,
                                "view_class": view_path,
                                "view_instance": view_class,
                                "permissions": [],
                                "warnings": [],
                            })
                    else:
                        for method, action in [('GET', 'list'), ('POST', 'create')]:
                            endpoint_id = slugify_id(f"ep:{url_pattern}:{action}:{method}")
                            endpoints.append({
                                "id": endpoint_id,
                                "url_pattern": url_pattern,
                                "http_method": method,
                                "action": action,
                                "view_class": view_path,
                                "view_instance": view_class,
                                "permissions": [],
                                "warnings": [],
                            })
            elif hasattr(callback, 'view_class'):
                view_class = callback.view_class
                view_path = f"{view_class.__module__}.{view_class.__name__}"
                url_pattern = normalize_url_pattern(prefix + str(pattern.pattern))
                
                if inspect.isclass(view_class) and issubclass(view_class, viewsets.ViewSet):
                    pattern_str = str(pattern.pattern)
                    if '{' in pattern_str or '<' in pattern_str:
                        for method, action in [('GET', 'retrieve'), ('PUT', 'update'), 
                                               ('PATCH', 'partial_update'), ('DELETE', 'destroy')]:
                            endpoint_id = slugify_id(f"ep:{url_pattern}:{action}:{method}")
                            endpoints.append({
                                "id": endpoint_id,
                                "url_pattern": url_pattern,
                                "http_method": method,
                                "action": action,
                                "view_class": view_path,
                                "view_instance": view_class,
                                "permissions": [],
                                "warnings": [],
                            })
                    else:
                        for method, action in [('GET', 'list'), ('POST', 'create')]:
                            endpoint_id = slugify_id(f"ep:{url_pattern}:{action}:{method}")
                            endpoints.append({
                                "id": endpoint_id,
                                "url_pattern": url_pattern,
                                "http_method": method,
                                "action": action,
                                "view_class": view_path,
                                "view_instance": view_class,
                                "permissions": [],
                                "warnings": [],
                            })
                else:
                    if inspect.isclass(view_class) and issubclass(view_class, APIView):
                        methods = []
                        for method in ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS']:
                            if hasattr(view_class, method.lower()):
                                methods.append(method)
                        if not methods:
                            methods = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']
                        for method in methods:
                            endpoint_id = slugify_id(f"ep:{url_pattern}:{method}")
                            endpoints.append({
                                "id": endpoint_id,
                                "url_pattern": url_pattern,
                                "http_method": method,
                                "action": None,
                                "view_class": view_path,
                                "view_instance": view_class,
                                "permissions": [],
                                "warnings": [],
                            })
            elif hasattr(callback, '__wrapped__'):
                wrapped = callback.__wrapped__
                view_path = f"{wrapped.__module__}.{wrapped.__name__}"
                url_pattern = normalize_url_pattern(prefix + str(pattern.pattern))
                methods = []
                if hasattr(callback, 'methods'):
                    methods = [m.upper() for m in callback.methods]
                elif hasattr(wrapped, '__wrapped__') and hasattr(wrapped.__wrapped__, 'methods'):
                    methods = [m.upper() for m in wrapped.__wrapped__.methods]
                else:
                    methods = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE']
                for method in methods:
                    endpoint_id = slugify_id(f"ep:{url_pattern}:{method}")
                    endpoints.append({
                        "id": endpoint_id,
                        "url_pattern": url_pattern,
                        "http_method": method,
                        "action": None,
                        "view_class": view_path,
                        "view_instance": callback,
                        "permissions": [],
                        "warnings": [],
                    })
    return endpoints


def collect_permissions():
    permissions = []
    permission_paths = set()
    default_permission_classes = api_settings.DEFAULT_PERMISSION_CLASSES
    default_paths = {f"{cls.__module__}.{cls.__name__}" for cls in default_permission_classes}
    
    try:
        core_permissions_module = importlib.import_module('core.permissions')
        for name, obj in inspect.getmembers(core_permissions_module, inspect.isclass):
            if issubclass(obj, (AllowAny, IsAuthenticated)) or hasattr(obj, 'has_permission'):
                class_path = f"{obj.__module__}.{obj.__name__}"
                if class_path not in permission_paths:
                    permission_paths.add(class_path)
                    is_builtin = obj.__module__.startswith('rest_framework.permissions')
                    is_project_custom = obj.__module__.startswith('core.permissions')
                    perm_type = 'builtin' if is_builtin else ('project_custom' if is_project_custom else 'unknown')
                    permissions.append({
                        "id": f"perm:{obj.__name__}",
                        "class_path": class_path,
                        "name": obj.__name__,
                        "module": obj.__module__,
                        "type": perm_type,
                        "is_global_default": class_path in default_paths,
                    })
    except ImportError:
        pass
    
    for cls in default_permission_classes:
        class_path = f"{cls.__module__}.{cls.__name__}"
        if class_path not in permission_paths:
            permission_paths.add(class_path)
            is_builtin = cls.__module__.startswith('rest_framework.permissions')
            permissions.append({
                "id": f"perm:{cls.__name__}",
                "class_path": class_path,
                "name": cls.__name__,
                "module": cls.__module__,
                "type": "builtin" if is_builtin else "unknown",
                "is_global_default": True,
            })
    
    return permissions


def resolve_endpoint_permissions(endpoint, default_permissions):
    permissions = []
    try:
        view_class = endpoint.get('view_instance')
        if not view_class:
            return [f"{cls.__module__}.{cls.__name__}" for cls in default_permissions]
        
        if not inspect.isclass(view_class):
            func = view_class
            permission_classes = None
            if hasattr(func, '__wrapped__'):
                wrapped = func.__wrapped__
                if hasattr(wrapped, 'permission_classes'):
                    permission_classes = wrapped.permission_classes
                elif hasattr(wrapped, '__wrapped__'):
                    deeper = wrapped.__wrapped__
                    if hasattr(deeper, 'permission_classes'):
                        permission_classes = deeper.permission_classes
            if not permission_classes and hasattr(func, 'cls'):
                if hasattr(func.cls, 'permission_classes'):
                    permission_classes = func.cls.permission_classes
            if permission_classes:
                for perm_cls in permission_classes:
                    class_path = f"{perm_cls.__module__}.{perm_cls.__name__}"
                    if class_path not in permissions:
                        permissions.append(class_path)
            else:
                permissions = [f"{cls.__module__}.{cls.__name__}" for cls in default_permissions]
            return permissions
        
        try:
            view = view_class()
            if isinstance(view, viewsets.ViewSet) and endpoint.get('action'):
                view.action = endpoint['action']
            if hasattr(view, 'get_permissions'):
                permission_instances = view.get_permissions()
            elif hasattr(view, 'permission_classes'):
                permission_instances = [cls() for cls in view.permission_classes]
            else:
                permission_instances = default_permissions
            for perm_instance in permission_instances:
                class_path = f"{perm_instance.__class__.__module__}.{perm_instance.__class__.__name__}"
                if class_path not in permissions:
                    permissions.append(class_path)
        except Exception:
            try:
                if hasattr(view_class, 'permission_classes'):
                    for perm_cls in view_class.permission_classes:
                        class_path = f"{perm_cls.__module__}.{perm_cls.__name__}"
                        if class_path not in permissions:
                            permissions.append(class_path)
                else:
                    permissions = [f"{cls.__module__}.{cls.__name__}" for cls in default_permissions]
            except Exception:
                permissions = [f"{cls.__module__}.{cls.__name__}" for cls in default_permissions]
    except Exception:
        permissions = [f"{cls.__module__}.{cls.__name__}" for cls in default_permissions]
    return permissions


def analyze_warnings(endpoint, default_permissions):
    warnings = []
    default_paths = {f"{cls.__module__}.{cls.__name__}" for cls in default_permissions}
    endpoint_perms = set(endpoint.get('permissions', []))
    if endpoint_perms == default_paths:
        warnings.append("uses_global_default_only")
    mutating_methods = {'POST', 'PUT', 'PATCH', 'DELETE'}
    if endpoint.get('http_method') in mutating_methods:
        if 'rest_framework.permissions.AllowAny' in endpoint.get('permissions', []):
            warnings.append("allow_any_on_mutating_http_method")
    return warnings


def build_data_model(endpoints, permissions):
    role_to_permission = []
    for perm in permissions:
        perm_path = perm['class_path']
        if perm_path in PERMISSION_ROLE_MAP:
            for role_id in PERMISSION_ROLE_MAP[perm_path]:
                role_to_permission.append([role_id, perm['id']])
    permission_to_endpoint = []
    for endpoint in endpoints:
        for perm_path in endpoint.get('permissions', []):
            perm_id = None
            for perm in permissions:
                if perm['class_path'] == perm_path:
                    perm_id = perm['id']
                    break
            if perm_id:
                permission_to_endpoint.append([perm_id, endpoint['id']])
    return {
        "roles": ROLES,
        "permissions": permissions,
        "endpoints": endpoints,
        "edges": {
            "role_to_permission": role_to_permission,
            "permission_to_endpoint": permission_to_endpoint,
        },
    }


def generate_markdown_report(data):
    lines = []
    lines.append("# DRF Permissions Report")
    lines.append("")
    lines.append("Bu rapor Django REST Framework endpoint'lerinin permission yapısını analiz eder.")
    lines.append("")
    total_endpoints = len(data['endpoints'])
    total_permissions = len(data['permissions'])
    total_warnings = sum(len(ep.get('warnings', [])) for ep in data['endpoints'])
    lines.append("## Özet")
    lines.append("")
    lines.append(f"- **Toplam Endpoint**: {total_endpoints}")
    lines.append(f"- **Toplam Permission Class**: {total_permissions}")
    lines.append(f"- **Toplam Uyarı**: {total_warnings}")
    lines.append("")
    lines.append("## Permission Classes")
    lines.append("")
    lines.append("| Name | Module | Type | Mapped Roles |")
    lines.append("|------|--------|------|--------------|")
    for perm in data['permissions']:
        mapped_roles = []
        if perm['class_path'] in PERMISSION_ROLE_MAP:
            for role_id in PERMISSION_ROLE_MAP[perm['class_path']]:
                for role in ROLES:
                    if role['id'] == role_id:
                        mapped_roles.append(role['label'])
                        break
        roles_str = ", ".join(mapped_roles) if mapped_roles else "-"
        lines.append(f"| {perm['name']} | {perm['module']} | {perm['type']} | {roles_str} |")
    lines.append("")
    lines.append("## Endpoints")
    lines.append("")
    lines.append("| URL | Method | Action | View | Permissions | Warnings |")
    lines.append("|-----|--------|--------|------|-------------|----------|")
    for endpoint in data['endpoints']:
        url = endpoint['url_pattern']
        method = endpoint['http_method']
        action = endpoint.get('action', '-')
        view = endpoint['view_class'].split('.')[-1]
        perm_names = []
        for perm_path in endpoint.get('permissions', []):
            for perm in data['permissions']:
                if perm['class_path'] == perm_path:
                    perm_names.append(perm['name'])
                    break
        perms_str = ", ".join(perm_names) if perm_names else "-"
        warnings_str = ", ".join(endpoint.get('warnings', [])) if endpoint.get('warnings') else "-"
        lines.append(f"| {url} | {method} | {action} | {view} | {perms_str} | {warnings_str} |")
    lines.append("")
    lines.append("## Permission & Endpoint Graph")
    lines.append("")
    lines.append("```mermaid")
    lines.append("graph TD")
    lines.append("")
    lines.append("  subgraph Roles")
    for role in data['roles']:
        node_id = slugify_id(role['id'])
        label = role['label'].replace('"', '\\"')
        lines.append(f'    {node_id}["{label}"]')
    lines.append("  end")
    lines.append("")
    lines.append("  subgraph Permissions")
    for perm in data['permissions']:
        node_id = slugify_id(perm['id'])
        label = perm['name'].replace('"', '\\"')
        lines.append(f'    {node_id}["Perm: {label}"]')
    lines.append("  end")
    lines.append("")
    lines.append("  subgraph Endpoints")
    for endpoint in data['endpoints']:
        node_id = slugify_id(endpoint['id'])
        url = endpoint['url_pattern']
        method = endpoint['http_method']
        action = endpoint.get('action', '')
        if action:
            label = f"{method} {url} ({action})"
        else:
            label = f"{method} {url}"
        label = label.replace('"', '\\"')
        lines.append(f'    {node_id}["{label}"]')
    lines.append("  end")
    lines.append("")
    for role_id, perm_id in data['edges']['role_to_permission']:
        role_node = slugify_id(role_id)
        perm_node = slugify_id(perm_id)
        lines.append(f"  {role_node} --> {perm_node}")
    for perm_id, ep_id in data['edges']['permission_to_endpoint']:
        perm_node = slugify_id(perm_id)
        ep_node = slugify_id(ep_id)
        lines.append(f"  {perm_node} --> {ep_node}")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


class Command(BaseCommand):
    help = 'Export DRF permissions report with Mermaid diagram'

    def add_arguments(self, parser):
        parser.add_argument(
            '--format',
            type=str,
            default='markdown',
            help='Output format (default: markdown)'
        )
        parser.add_argument(
            '--output',
            type=str,
            default=None,
            help='Output file path (if not provided, output to stdout)'
        )
        parser.add_argument(
            '--show-json',
            action='store_true',
            help='Show JSON data model (for debugging)'
        )

    def handle(self, *args, **options):
        try:
            self.stdout.write(self.style.SUCCESS('Starting DRF permissions analysis...'))
            resolver = get_resolver()
            endpoints = collect_endpoints(resolver)
            self.stdout.write(self.style.SUCCESS(f'Found {len(endpoints)} endpoints'))
            permissions = collect_permissions()
            self.stdout.write(self.style.SUCCESS(f'Found {len(permissions)} permission classes'))
            default_permissions = api_settings.DEFAULT_PERMISSION_CLASSES
            for endpoint in endpoints:
                endpoint['permissions'] = resolve_endpoint_permissions(endpoint, default_permissions)
                endpoint['warnings'] = analyze_warnings(endpoint, default_permissions)
            data = build_data_model(endpoints, permissions)
            
            # Show JSON if requested
            if options.get('show_json'):
                self.stdout.write(self.style.SUCCESS('\n=== JSON Data Model ==='))
                self.stdout.write(json.dumps(data, indent=2, ensure_ascii=False))
                self.stdout.write('\n')
            
            # Generate report based on format
            output_format = options.get('format', 'markdown').lower()
            if output_format == 'markdown':
                report = generate_markdown_report(data)
            else:
                self.stdout.write(self.style.ERROR(f'Unsupported format: {output_format}'))
                return
            
            # Output handling
            output_path = options.get('output')
            if output_path:
                # Write to file
                output_path = os.path.abspath(output_path)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(report)
                self.stdout.write(self.style.SUCCESS(f'\n✓ Report generated: {output_path}'))
            else:
                # Write to stdout
                self.stdout.write(report)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
            if options.get('verbosity', 1) >= 2:
                self.stdout.write(traceback.format_exc())
            raise

