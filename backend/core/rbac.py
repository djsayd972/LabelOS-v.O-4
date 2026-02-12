# LabelOS Enterprise Core - RBAC & Permissions System
# Phase 1.3: Enterprise Role-Based Access Control
#
# DESIGN PRINCIPLES:
# - Granular permissions: Module → Action → Field level
# - Role inheritance support
# - Dynamic permission assignment
# - Finance/Legal modules require elevated permissions
# - Workspace-level role customization

from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Set, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import logging

logger = logging.getLogger("labelos.rbac")


# ============== PERMISSION LEVELS ==============

class PermissionLevel(str, Enum):
    """Permission granularity levels"""
    MODULE = "module"      # Can access module at all
    ACTION = "action"      # Can perform specific action
    FIELD = "field"        # Can view/edit specific field
    SCOPE = "scope"        # Scope of access (own, team, all)


class ActionType(str, Enum):
    """Standard CRUD actions"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXPORT = "export"
    APPROVE = "approve"
    ADMIN = "admin"


class AccessScope(str, Enum):
    """Scope of data access"""
    NONE = "none"          # No access
    OWN = "own"            # Only own records
    ASSIGNED = "assigned"  # Records assigned to user
    DEPARTMENT = "dept"    # Department records
    TEAM = "team"          # Team records (non-restricted)
    ALL = "all"            # All workspace records


# ============== MODULE DEFINITIONS ==============

class Module(str, Enum):
    """LabelOS modules"""
    # Core
    DASHBOARD = "dashboard"
    WORKSPACE = "workspace"
    SETTINGS = "settings"
    
    # Operations
    ARTISTS = "artists"
    PROJECTS = "projects"
    RELEASES = "releases"
    TASKS = "tasks"
    PLANNING = "planning"
    
    # Business
    FINANCE = "finance"
    LEGAL = "legal"
    CONTRACTS = "contracts"
    
    # Distribution
    DSP_OPS = "dsp_ops"
    DISTRIBUTION = "distribution"
    
    # Team
    TEAM = "team"
    INVITATIONS = "invitations"
    
    # Communication
    NOTIFICATIONS = "notifications"
    COMMENTS = "comments"
    
    # System
    AUDIT = "audit"
    BILLING = "billing"
    ADMIN = "admin"


# ============== SENSITIVE FIELDS ==============
# Fields that require elevated access

RESTRICTED_FIELDS = {
    # Finance module
    Module.FINANCE: {
        "salary": ["FINANCE_ADMIN", "SYSTEM_ADMIN"],
        "bank_account": ["FINANCE_ADMIN", "SYSTEM_ADMIN"],
        "tax_id": ["FINANCE_ADMIN", "SYSTEM_ADMIN", "LEGAL_ADMIN"],
        "profit_margin": ["FINANCE_ADMIN", "SYSTEM_ADMIN", "LABEL_ADMIN"],
        "royalty_rate": ["FINANCE_ADMIN", "SYSTEM_ADMIN", "LEGAL_ADMIN"],
    },
    # Legal module
    Module.LEGAL: {
        "contract_terms": ["LEGAL_ADMIN", "SYSTEM_ADMIN"],
        "settlement_amount": ["LEGAL_ADMIN", "SYSTEM_ADMIN", "FINANCE_ADMIN"],
        "legal_status": ["LEGAL_ADMIN", "SYSTEM_ADMIN"],
    },
    # Team module
    Module.TEAM: {
        "salary": ["SYSTEM_ADMIN"],
        "personal_email": ["SYSTEM_ADMIN", "LABEL_ADMIN"],
        "phone": ["SYSTEM_ADMIN", "LABEL_ADMIN", "OPS_MANAGER"],
    }
}


# ============== ROLE DEFINITIONS ==============

class RoleDefinition(BaseModel):
    """Complete role definition with permissions"""
    name: str
    display_name: str
    description: str
    level: int  # Higher = more access
    inherits_from: Optional[str] = None
    
    # Module permissions: {module: {action: scope}}
    permissions: Dict[str, Dict[str, str]] = Field(default_factory=dict)
    
    # Field-level overrides
    field_access: Dict[str, List[str]] = Field(default_factory=dict)
    
    # Restrictions
    is_system: bool = False  # Cannot be deleted
    can_manage_roles: List[str] = Field(default_factory=list)  # Roles this role can manage


# Default LabelOS roles
DEFAULT_ROLES: Dict[str, RoleDefinition] = {
    "SYSTEM_ADMIN": RoleDefinition(
        name="SYSTEM_ADMIN",
        display_name="Super Administrateur",
        description="Contrôle total du workspace",
        level=1000,
        is_system=True,
        can_manage_roles=["LABEL_ADMIN", "OPS_MANAGER", "FINANCE_ADMIN", "LEGAL_ADMIN", 
                         "CREATIVE_USER", "ARTIST_USER", "FINANCE_RESTRICT", "PARTNER_VIEW"],
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.ALL},
            Module.WORKSPACE: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.ADMIN: AccessScope.ALL
            },
            Module.SETTINGS: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.ARTISTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.PROJECTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.RELEASES: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.TASKS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.PLANNING: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.FINANCE: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL,
                ActionType.EXPORT: AccessScope.ALL
            },
            Module.LEGAL: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.CONTRACTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.DSP_OPS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.TEAM: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.ADMIN: AccessScope.ALL
            },
            Module.INVITATIONS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.AUDIT: {
                ActionType.READ: AccessScope.ALL,
                ActionType.EXPORT: AccessScope.ALL
            },
            Module.BILLING: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.ADMIN: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.ADMIN: AccessScope.ALL
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL,
                ActionType.CREATE: AccessScope.ALL
            },
            Module.COMMENTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            }
        }
    ),
    
    "LABEL_ADMIN": RoleDefinition(
        name="LABEL_ADMIN",
        display_name="Admin Label",
        description="Administration du label sans accès facturation",
        level=500,
        inherits_from=None,
        is_system=True,
        can_manage_roles=["OPS_MANAGER", "CREATIVE_USER", "ARTIST_USER", "FINANCE_RESTRICT", "PARTNER_VIEW"],
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.ALL},
            Module.WORKSPACE: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.TEAM
            },
            Module.SETTINGS: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.TEAM
            },
            Module.ARTISTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.PROJECTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.RELEASES: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.TASKS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.PLANNING: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.FINANCE: {
                ActionType.READ: AccessScope.TEAM,  # Can see team finance, not salary
                ActionType.APPROVE: AccessScope.TEAM
            },
            Module.LEGAL: {
                ActionType.READ: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.TEAM
            },
            Module.CONTRACTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.TEAM
            },
            Module.DSP_OPS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.TEAM: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.TEAM,
                ActionType.ADMIN: AccessScope.TEAM
            },
            Module.INVITATIONS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL
            },
            Module.AUDIT: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL,
                ActionType.CREATE: AccessScope.ALL
            },
            Module.COMMENTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.OWN
            }
        }
    ),
    
    "OPS_MANAGER": RoleDefinition(
        name="OPS_MANAGER",
        display_name="Ops Manager",
        description="Gestion opérationnelle quotidienne",
        level=300,
        is_system=True,
        can_manage_roles=["CREATIVE_USER", "ARTIST_USER"],
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.TEAM},
            Module.ARTISTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.PROJECTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.RELEASES: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.TASKS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.OWN
            },
            Module.PLANNING: {
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.TEAM
            },
            Module.DSP_OPS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL
            },
            Module.TEAM: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL,
                ActionType.CREATE: AccessScope.ALL
            },
            Module.COMMENTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.OWN
            }
        }
    ),
    
    "FINANCE_ADMIN": RoleDefinition(
        name="FINANCE_ADMIN",
        display_name="Directeur Finance",
        description="Contrôle total du module finance",
        level=400,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.ALL},
            Module.FINANCE: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL,
                ActionType.EXPORT: AccessScope.ALL
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.ALL  # Budget view
            },
            Module.LEGAL: {
                ActionType.READ: AccessScope.TEAM  # Contract amounts
            },
            Module.CONTRACTS: {
                ActionType.READ: AccessScope.ALL
            },
            Module.AUDIT: {
                ActionType.READ: AccessScope.ALL,
                ActionType.EXPORT: AccessScope.ALL
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            }
        },
        field_access={
            "salary": ["read", "update"],
            "bank_account": ["read", "update"],
            "profit_margin": ["read", "update"],
            "royalty_rate": ["read"]
        }
    ),
    
    "LEGAL_ADMIN": RoleDefinition(
        name="LEGAL_ADMIN",
        display_name="Directeur Juridique",
        description="Contrôle du module juridique et contrats",
        level=400,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.ALL},
            Module.LEGAL: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.CONTRACTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.UPDATE: AccessScope.ALL,
                ActionType.DELETE: AccessScope.ALL,
                ActionType.APPROVE: AccessScope.ALL
            },
            Module.ARTISTS: {
                ActionType.READ: AccessScope.ALL  # Contract-related
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.ALL
            },
            Module.AUDIT: {
                ActionType.READ: AccessScope.ALL
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            }
        },
        field_access={
            "contract_terms": ["read", "update"],
            "settlement_amount": ["read", "update"],
            "legal_status": ["read", "update"]
        }
    ),
    
    "CREATIVE_USER": RoleDefinition(
        name="CREATIVE_USER",
        display_name="Créatif",
        description="Équipe créative - tâches et projets",
        level=200,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.ASSIGNED},
            Module.ARTISTS: {
                ActionType.READ: AccessScope.ALL
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.ASSIGNED,
                ActionType.UPDATE: AccessScope.ASSIGNED
            },
            Module.RELEASES: {
                ActionType.READ: AccessScope.ASSIGNED,
                ActionType.UPDATE: AccessScope.ASSIGNED
            },
            Module.TASKS: {
                ActionType.CREATE: AccessScope.OWN,
                ActionType.READ: AccessScope.ASSIGNED,
                ActionType.UPDATE: AccessScope.ASSIGNED
            },
            Module.PLANNING: {
                ActionType.READ: AccessScope.ASSIGNED
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            },
            Module.COMMENTS: {
                ActionType.CREATE: AccessScope.ALL,
                ActionType.READ: AccessScope.ALL,
                ActionType.DELETE: AccessScope.OWN
            }
        }
    ),
    
    "ARTIST_USER": RoleDefinition(
        name="ARTIST_USER",
        display_name="Artiste",
        description="Accès artiste - projets et planning personnels",
        level=100,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.OWN},
            Module.ARTISTS: {
                ActionType.READ: AccessScope.OWN
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.ASSIGNED
            },
            Module.RELEASES: {
                ActionType.READ: AccessScope.ASSIGNED
            },
            Module.TASKS: {
                ActionType.READ: AccessScope.ASSIGNED,
                ActionType.UPDATE: AccessScope.ASSIGNED
            },
            Module.PLANNING: {
                ActionType.READ: AccessScope.OWN
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            },
            Module.COMMENTS: {
                ActionType.CREATE: AccessScope.ASSIGNED,
                ActionType.READ: AccessScope.ASSIGNED
            }
        }
    ),
    
    "FINANCE_RESTRICT": RoleDefinition(
        name="FINANCE_RESTRICT",
        display_name="Finance (Restreint)",
        description="Accès finance en lecture seule",
        level=150,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.TEAM},
            Module.FINANCE: {
                ActionType.READ: AccessScope.TEAM,
                ActionType.CREATE: AccessScope.OWN  # Can create expense requests
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            }
        }
    ),
    
    "PARTNER_VIEW": RoleDefinition(
        name="PARTNER_VIEW",
        display_name="Partenaire (Lecture)",
        description="Accès partenaire en lecture seule",
        level=50,
        is_system=True,
        permissions={
            Module.DASHBOARD: {ActionType.READ: AccessScope.TEAM},
            Module.ARTISTS: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.PROJECTS: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.RELEASES: {
                ActionType.READ: AccessScope.TEAM
            },
            Module.NOTIFICATIONS: {
                ActionType.READ: AccessScope.ALL
            }
        }
    )
}


# ============== RBAC ENGINE ==============

class RBACEngine:
    """
    Enterprise RBAC engine with granular permissions.
    """
    
    def __init__(self, db):
        self.db = db
        self._role_cache: Dict[str, RoleDefinition] = {}
        self._custom_roles: Dict[str, Dict[str, RoleDefinition]] = {}  # tenant_id -> roles
    
    async def initialize(self):
        """Load custom roles from database"""
        custom_roles = await self.db.custom_roles.find({}).to_list(1000)
        for role in custom_roles:
            tenant_id = role.get("tenant_id")
            if tenant_id not in self._custom_roles:
                self._custom_roles[tenant_id] = {}
            self._custom_roles[tenant_id][role["name"]] = RoleDefinition(**role)
    
    def get_role(self, role_name: str, tenant_id: Optional[str] = None) -> RoleDefinition:
        """
        Get role definition.
        First checks tenant custom roles, then defaults.
        """
        # Check custom roles for tenant
        if tenant_id and tenant_id in self._custom_roles:
            if role_name in self._custom_roles[tenant_id]:
                return self._custom_roles[tenant_id][role_name]
        
        # Check default roles
        if role_name in DEFAULT_ROLES:
            return DEFAULT_ROLES[role_name]
        
        # Fallback to PARTNER_VIEW (most restricted)
        logger.warning(f"Unknown role '{role_name}', falling back to PARTNER_VIEW")
        return DEFAULT_ROLES["PARTNER_VIEW"]
    
    def check_permission(
        self,
        role_name: str,
        module: str,
        action: str,
        tenant_id: Optional[str] = None
    ) -> AccessScope:
        """
        Check if role has permission for module/action.
        Returns the access scope (NONE if not permitted).
        """
        role = self.get_role(role_name, tenant_id)
        
        # Get module permissions
        module_perms = role.permissions.get(module, {})
        
        # Get action scope
        scope = module_perms.get(action, AccessScope.NONE)
        
        return AccessScope(scope) if isinstance(scope, str) else scope
    
    def check_field_access(
        self,
        role_name: str,
        module: str,
        field_name: str,
        action: str = "read",
        tenant_id: Optional[str] = None
    ) -> bool:
        """
        Check if role can access specific field.
        Some fields (salary, bank_account) are restricted.
        """
        # Check if field is restricted
        restricted = RESTRICTED_FIELDS.get(module, {}).get(field_name)
        
        if not restricted:
            # Field is not restricted, check normal permission
            scope = self.check_permission(role_name, module, action, tenant_id)
            return scope != AccessScope.NONE
        
        # Field is restricted - check if role is in allowed list
        return role_name in restricted
    
    def has_module_access(
        self,
        role_name: str,
        module: str,
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if role has any access to module"""
        role = self.get_role(role_name, tenant_id)
        return module in role.permissions
    
    def can_manage_role(
        self,
        manager_role: str,
        target_role: str,
        tenant_id: Optional[str] = None
    ) -> bool:
        """Check if manager_role can manage target_role"""
        role = self.get_role(manager_role, tenant_id)
        return target_role in role.can_manage_roles
    
    def get_role_level(self, role_name: str, tenant_id: Optional[str] = None) -> int:
        """Get role hierarchy level"""
        role = self.get_role(role_name, tenant_id)
        return role.level
    
    def get_accessible_modules(
        self,
        role_name: str,
        tenant_id: Optional[str] = None
    ) -> List[str]:
        """Get list of modules accessible by role"""
        role = self.get_role(role_name, tenant_id)
        return list(role.permissions.keys())
    
    def filter_fields(
        self,
        data: Dict[str, Any],
        role_name: str,
        module: str,
        tenant_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Filter data to only include fields accessible by role.
        Removes restricted fields user cannot see.
        """
        restricted = RESTRICTED_FIELDS.get(module, {})
        
        if not restricted:
            return data
        
        filtered = {}
        for key, value in data.items():
            if key in restricted:
                if self.check_field_access(role_name, module, key, "read", tenant_id):
                    filtered[key] = value
                # else: field is filtered out
            else:
                filtered[key] = value
        
        return filtered
    
    async def create_custom_role(
        self,
        tenant_id: str,
        role_def: RoleDefinition,
        created_by: str
    ) -> RoleDefinition:
        """Create a custom role for a workspace"""
        # Validate role name doesn't conflict with system roles
        if role_def.name in DEFAULT_ROLES and DEFAULT_ROLES[role_def.name].is_system:
            raise ValueError(f"Cannot override system role: {role_def.name}")
        
        role_dict = role_def.model_dump()
        role_dict["tenant_id"] = tenant_id
        role_dict["created_by"] = created_by
        role_dict["created_at"] = datetime.now(timezone.utc).isoformat()
        role_dict["is_system"] = False  # Custom roles are never system
        
        await self.db.custom_roles.insert_one(role_dict)
        
        # Update cache
        if tenant_id not in self._custom_roles:
            self._custom_roles[tenant_id] = {}
        self._custom_roles[tenant_id][role_def.name] = role_def
        
        return role_def
    
    async def update_custom_role(
        self,
        tenant_id: str,
        role_name: str,
        updates: Dict,
        updated_by: str
    ) -> Optional[RoleDefinition]:
        """Update a custom role"""
        # Cannot update system roles
        if role_name in DEFAULT_ROLES and DEFAULT_ROLES[role_name].is_system:
            raise ValueError(f"Cannot modify system role: {role_name}")
        
        updates["updated_by"] = updated_by
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        result = await self.db.custom_roles.update_one(
            {"tenant_id": tenant_id, "name": role_name},
            {"$set": updates}
        )
        
        if result.modified_count > 0:
            # Refresh cache
            role = await self.db.custom_roles.find_one(
                {"tenant_id": tenant_id, "name": role_name},
                {"_id": 0}
            )
            if role:
                role_def = RoleDefinition(**role)
                self._custom_roles[tenant_id][role_name] = role_def
                return role_def
        
        return None
    
    async def delete_custom_role(self, tenant_id: str, role_name: str) -> bool:
        """Delete a custom role"""
        if role_name in DEFAULT_ROLES and DEFAULT_ROLES[role_name].is_system:
            raise ValueError(f"Cannot delete system role: {role_name}")
        
        result = await self.db.custom_roles.delete_one({
            "tenant_id": tenant_id,
            "name": role_name
        })
        
        if result.deleted_count > 0:
            if tenant_id in self._custom_roles and role_name in self._custom_roles[tenant_id]:
                del self._custom_roles[tenant_id][role_name]
            return True
        
        return False
    
    def get_all_roles(self, tenant_id: Optional[str] = None) -> List[RoleDefinition]:
        """Get all roles (system + custom for tenant)"""
        roles = list(DEFAULT_ROLES.values())
        
        if tenant_id and tenant_id in self._custom_roles:
            roles.extend(self._custom_roles[tenant_id].values())
        
        return sorted(roles, key=lambda r: r.level, reverse=True)
    
    def export_permissions_matrix(self, tenant_id: Optional[str] = None) -> Dict:
        """Export full permissions matrix for documentation/UI"""
        roles = self.get_all_roles(tenant_id)
        
        matrix = {
            "roles": [],
            "modules": [m.value for m in Module],
            "actions": [a.value for a in ActionType],
            "scopes": [s.value for s in AccessScope]
        }
        
        for role in roles:
            role_data = {
                "name": role.name,
                "display_name": role.display_name,
                "level": role.level,
                "is_system": role.is_system,
                "permissions": role.permissions,
                "can_manage": role.can_manage_roles
            }
            matrix["roles"].append(role_data)
        
        return matrix


# ============== FACTORY ==============

def create_rbac_engine(db) -> RBACEngine:
    """Create RBAC engine instance"""
    return RBACEngine(db)
