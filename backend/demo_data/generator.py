# LabelOS V3 - Demo Data Generator
# Creates sample data for new workspaces
# NON-DESTRUCTIVE: Additive only, no existing data modified

from datetime import datetime, timezone, timedelta
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

demo_router = APIRouter(prefix="/api/demo", tags=["demo"])

# ============== DEMO DATA TEMPLATES ==============

DEMO_ARTISTS = [
    {
        "name": "Luna Nova",
        "genre": "Électro Pop",
        "bio": "Artiste émergente avec un son unique mélangeant synthés vintage et beats modernes.",
        "social_links": {"spotify": "https://spotify.com", "instagram": "https://instagram.com"}
    },
    {
        "name": "The Midnight Collective",
        "genre": "Indie Rock",
        "bio": "Groupe de 4 musiciens explorant les frontières du rock alternatif.",
        "social_links": {"spotify": "https://spotify.com", "youtube": "https://youtube.com"}
    },
    {
        "name": "DJ Kairos",
        "genre": "House / Techno",
        "bio": "Producteur et DJ basé à Paris, résident de clubs légendaires.",
        "social_links": {"soundcloud": "https://soundcloud.com", "instagram": "https://instagram.com"}
    }
]

DEMO_RELEASES = [
    {
        "title": "Neon Dreams",
        "artist_name": "Luna Nova",
        "type": "ALBUM",
        "status": "RELEASED",
        "release_date": (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(),
        "tracks_count": 12,
        "genre": "Électro Pop",
        "description": "Premier album studio, 12 titres explorant les thèmes de la nuit urbaine."
    },
    {
        "title": "Electric Sunrise",
        "artist_name": "Luna Nova",
        "type": "SINGLE",
        "status": "SCHEDULED",
        "release_date": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
        "tracks_count": 1,
        "genre": "Électro Pop",
        "description": "Nouveau single prévu pour le mois prochain."
    },
    {
        "title": "Concrete Jungle EP",
        "artist_name": "The Midnight Collective",
        "type": "EP",
        "status": "IN_PROGRESS",
        "release_date": None,
        "tracks_count": 5,
        "genre": "Indie Rock",
        "description": "EP en cours de production, mix prévu semaine prochaine."
    },
    {
        "title": "After Hours Vol. 1",
        "artist_name": "DJ Kairos",
        "type": "COMPILATION",
        "status": "REVIEW",
        "release_date": (datetime.now(timezone.utc) + timedelta(days=45)).isoformat(),
        "tracks_count": 8,
        "genre": "House / Techno",
        "description": "Compilation de sets live enregistrés cet été."
    },
    {
        "title": "Untitled Project",
        "artist_name": "Luna Nova",
        "type": "ALBUM",
        "status": "DRAFT",
        "release_date": None,
        "tracks_count": 0,
        "genre": "Électro Pop",
        "description": "Nouvel album en cours d'écriture."
    }
]

DEMO_TASKS = [
    {
        "title": "Finaliser le mix de 'Electric Sunrise'",
        "description": "Révisions finales du mix avec l'ingénieur son",
        "priority": "high",
        "status": "IN_PROGRESS",
        "due_date": (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
        "category": "Production"
    },
    {
        "title": "Valider l'artwork album",
        "description": "Review des 3 propositions du graphiste",
        "priority": "medium",
        "status": "TODO",
        "due_date": (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
        "category": "Creative"
    },
    {
        "title": "Contrat distribution - signature",
        "description": "Finaliser et signer le contrat avec le distributeur",
        "priority": "high",
        "status": "TODO",
        "due_date": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        "category": "Legal"
    },
    {
        "title": "Préparer le dossier presse",
        "description": "Photos, bio, liens streaming pour la sortie",
        "priority": "medium",
        "status": "TODO",
        "due_date": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
        "category": "Marketing"
    },
    {
        "title": "Planifier shooting vidéo clip",
        "description": "Coordonner équipe et lieu pour le tournage",
        "priority": "low",
        "status": "TODO",
        "due_date": (datetime.now(timezone.utc) + timedelta(days=21)).isoformat(),
        "category": "Creative"
    },
    {
        "title": "Review contrats artistes",
        "description": "Vérification annuelle des termes contractuels",
        "priority": "medium",
        "status": "COMPLETED",
        "due_date": (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(),
        "category": "Legal"
    }
]

DEMO_TEAM_MEMBERS = [
    {
        "name": "Sophie Martin",
        "role": "LABEL_ADMIN",
        "department": "Direction",
        "email": "sophie@demo-label.com"
    },
    {
        "name": "Thomas Dubois",
        "role": "OPS_MANAGER",
        "department": "Production",
        "email": "thomas@demo-label.com"
    },
    {
        "name": "Camille Laurent",
        "role": "CREATIVE_USER",
        "department": "Création",
        "email": "camille@demo-label.com"
    },
    {
        "name": "Marc Petit",
        "role": "FINANCE_RESTRICT",
        "department": "Finance",
        "email": "marc@demo-label.com"
    }
]


def create_demo_routes(db, get_current_user):
    """Create demo data API routes"""
    
    @demo_router.post("/generate")
    async def generate_demo_data(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Generate demo data for the current workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace found")
        
        # Check if demo data already exists
        existing_artists = await db.artists.count_documents({"tenant_id": workspace_id, "is_demo": True})
        if existing_artists > 0:
            return {"message": "Demo data already exists", "status": "skipped"}
        
        now = datetime.now(timezone.utc).isoformat()
        created_items = {"artists": 0, "releases": 0, "tasks": 0}
        
        # Create demo artists
        artist_id_map = {}
        for artist_data in DEMO_ARTISTS:
            artist_id = str(uuid.uuid4())
            artist = {
                "id": artist_id,
                "tenant_id": workspace_id,
                "is_demo": True,
                "created_at": now,
                "updated_at": now,
                **artist_data
            }
            await db.artists.insert_one(artist)
            artist_id_map[artist_data["name"]] = artist_id
            created_items["artists"] += 1
        
        # Create demo releases
        for release_data in DEMO_RELEASES:
            release_id = str(uuid.uuid4())
            artist_name = release_data.pop("artist_name")
            release = {
                "id": release_id,
                "tenant_id": workspace_id,
                "artist_id": artist_id_map.get(artist_name),
                "artist_name": artist_name,
                "is_demo": True,
                "created_at": now,
                "updated_at": now,
                **release_data
            }
            await db.releases.insert_one(release)
            created_items["releases"] += 1
        
        # Create demo tasks
        for task_data in DEMO_TASKS:
            task_id = str(uuid.uuid4())
            task = {
                "id": task_id,
                "tenant_id": workspace_id,
                "is_demo": True,
                "assigned_to": None,
                "created_by": user["id"],
                "created_at": now,
                "updated_at": now,
                **task_data
            }
            await db.tasks.insert_one(task)
            created_items["tasks"] += 1
        
        return {
            "message": "Demo data generated successfully",
            "status": "created",
            "created": created_items
        }
    
    @demo_router.delete("/clear")
    async def clear_demo_data(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Clear all demo data from the current workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace found")
        
        # Only delete items marked as demo
        deleted = {
            "artists": 0,
            "releases": 0,
            "tasks": 0
        }
        
        result = await db.artists.delete_many({"tenant_id": workspace_id, "is_demo": True})
        deleted["artists"] = result.deleted_count
        
        result = await db.releases.delete_many({"tenant_id": workspace_id, "is_demo": True})
        deleted["releases"] = result.deleted_count
        
        result = await db.tasks.delete_many({"tenant_id": workspace_id, "is_demo": True})
        deleted["tasks"] = result.deleted_count
        
        return {
            "message": "Demo data cleared",
            "deleted": deleted
        }
    
    @demo_router.get("/status")
    async def get_demo_status(
        user: dict = Depends(get_current_user)
    ):
        """Check if demo data exists in the workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace found")
        
        counts = {
            "artists": await db.artists.count_documents({"tenant_id": workspace_id, "is_demo": True}),
            "releases": await db.releases.count_documents({"tenant_id": workspace_id, "is_demo": True}),
            "tasks": await db.tasks.count_documents({"tenant_id": workspace_id, "is_demo": True})
        }
        
        has_demo_data = any(v > 0 for v in counts.values())
        
        return {
            "has_demo_data": has_demo_data,
            "counts": counts
        }
    
    return demo_router


# ============== RELEASE TEMPLATES ==============

RELEASE_TEMPLATES = {
    "single": {
        "name": "Single Standard",
        "description": "Template pour sortie single avec artwork et métadonnées",
        "type": "SINGLE",
        "tracks_count": 1,
        "checklist": [
            {"task": "Master audio finalisé", "category": "Production"},
            {"task": "Artwork validé (3000x3000px)", "category": "Creative"},
            {"task": "Métadonnées complètes", "category": "Distribution"},
            {"task": "ISRC généré", "category": "Distribution"},
            {"task": "Dossier presse prêt", "category": "Marketing"},
            {"task": "Posts réseaux sociaux planifiés", "category": "Marketing"}
        ]
    },
    "ep": {
        "name": "EP (3-6 titres)",
        "description": "Template pour sortie EP avec planning production",
        "type": "EP",
        "tracks_count": 5,
        "checklist": [
            {"task": "Tous les masters finalisés", "category": "Production"},
            {"task": "Séquençage validé", "category": "Production"},
            {"task": "Artwork et livret", "category": "Creative"},
            {"task": "Crédits et splits royalties", "category": "Legal"},
            {"task": "Distribution programmée", "category": "Distribution"},
            {"task": "Plan promo 4 semaines", "category": "Marketing"},
            {"task": "Playlisting soumis", "category": "Marketing"}
        ]
    },
    "album": {
        "name": "Album Complet",
        "description": "Template pour sortie album avec workflow complet",
        "type": "ALBUM",
        "tracks_count": 12,
        "checklist": [
            {"task": "Pré-production validée", "category": "Production"},
            {"task": "Enregistrement terminé", "category": "Production"},
            {"task": "Mix validé", "category": "Production"},
            {"task": "Mastering validé", "category": "Production"},
            {"task": "Artwork principal", "category": "Creative"},
            {"task": "Photos promo", "category": "Creative"},
            {"task": "Vidéo clip (single lead)", "category": "Creative"},
            {"task": "Contrats signés", "category": "Legal"},
            {"task": "Splits royalties finalisés", "category": "Legal"},
            {"task": "Distribution 4 semaines avant", "category": "Distribution"},
            {"task": "Plan marketing 8 semaines", "category": "Marketing"},
            {"task": "Relations presse", "category": "Marketing"},
            {"task": "Campagne ads", "category": "Marketing"}
        ]
    }
}

TASK_TEMPLATES = {
    "release_prep": {
        "name": "Préparation Sortie",
        "tasks": [
            {"title": "Valider le master final", "priority": "high", "category": "Production"},
            {"title": "Créer/valider artwork", "priority": "high", "category": "Creative"},
            {"title": "Remplir métadonnées distribution", "priority": "high", "category": "Distribution"},
            {"title": "Préparer dossier presse", "priority": "medium", "category": "Marketing"},
            {"title": "Planifier posts sociaux", "priority": "medium", "category": "Marketing"}
        ]
    },
    "contract_onboarding": {
        "name": "Onboarding Artiste",
        "tasks": [
            {"title": "Signer contrat artiste", "priority": "high", "category": "Legal"},
            {"title": "Collecter documents identité", "priority": "high", "category": "Legal"},
            {"title": "Configurer splits royalties", "priority": "high", "category": "Finance"},
            {"title": "Créer profil artiste", "priority": "medium", "category": "Admin"},
            {"title": "Réunion introduction équipe", "priority": "low", "category": "Admin"}
        ]
    },
    "marketing_campaign": {
        "name": "Campagne Marketing",
        "tasks": [
            {"title": "Définir budget campagne", "priority": "high", "category": "Finance"},
            {"title": "Créer visuels ads", "priority": "high", "category": "Creative"},
            {"title": "Configurer Meta Ads", "priority": "medium", "category": "Marketing"},
            {"title": "Configurer TikTok Ads", "priority": "medium", "category": "Marketing"},
            {"title": "Soumettre aux playlists", "priority": "medium", "category": "Marketing"},
            {"title": "Envoyer aux médias/blogs", "priority": "medium", "category": "Marketing"},
            {"title": "Analyser résultats J+7", "priority": "low", "category": "Marketing"}
        ]
    }
}
