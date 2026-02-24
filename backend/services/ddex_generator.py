# LabelOS - DDEX ERN Generator
# Complete DDEX ERN 4.3 compatible with Spotify, Apple Music, and major DSPs

import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom
from enum import Enum

logger = logging.getLogger(__name__)


class DDEXReleaseType(str, Enum):
    """DDEX Release Types"""
    ALBUM = "Album"
    SINGLE = "Single"
    EP = "EP"
    BUNDLE = "Bundle"
    COMPILATION = "Compilation"


class DDEXParentalWarning(str, Enum):
    """DDEX Parental Warning Types"""
    EXPLICIT = "Explicit"
    NOT_EXPLICIT = "NotExplicit"
    EDITED = "Edited"
    UNKNOWN = "Unknown"


class DDEXTerritoryCode(str, Enum):
    """Common territory codes"""
    WORLDWIDE = "Worldwide"
    US = "US"
    GB = "GB"
    FR = "FR"
    DE = "DE"


# DDEX Namespaces
DDEX_NAMESPACES = {
    "ern": "http://ddex.net/xml/ern/43",
    "xs": "http://www.w3.org/2001/XMLSchema-instance"
}


class DDEXGenerator:
    """
    DDEX ERN 4.3 Generator
    
    Generates complete ERN (Electronic Release Notification) XML files
    compatible with:
    - Spotify
    - Apple Music  
    - Amazon Music
    - Deezer
    - YouTube Music
    - Tidal
    - And other major DSPs
    """
    
    VERSION = "4.3"
    SCHEMA_VERSION = "ern/43"
    
    def __init__(
        self,
        sender_name: str = "LabelOS",
        sender_dpid: str = "PADPIDA2023010301L",  # Example DPID
        sender_party_id: str = "ISNI:0000000123456789"
    ):
        self.sender_name = sender_name
        self.sender_dpid = sender_dpid
        self.sender_party_id = sender_party_id
    
    def generate(
        self,
        release: Dict,
        tracks: List[Dict],
        artist: Dict,
        label: Dict,
        recipient: str = "DSP",
        territories: List[str] = None
    ) -> str:
        """
        Generate complete DDEX ERN XML
        
        Args:
            release: Release data with UPC, title, type, dates
            tracks: List of tracks with ISRC, title, duration, etc.
            artist: Artist data with name, IDs
            label: Label/workspace data
            recipient: DSP recipient name
            territories: List of territory codes (default: Worldwide)
        
        Returns:
            Complete ERN XML as string
        """
        territories = territories or [DDEXTerritoryCode.WORLDWIDE.value]
        
        # Create root element with namespaces
        root = Element("ern:NewReleaseMessage")
        root.set("xmlns:ern", DDEX_NAMESPACES["ern"])
        root.set("xmlns:xs", DDEX_NAMESPACES["xs"])
        root.set("MessageSchemaVersionId", self.SCHEMA_VERSION)
        root.set("LanguageAndScriptCode", "en")
        root.set("ReleaseProfileVersionId", "CommonReleaseTypes/14/AudioSingle")
        
        # Add sections
        self._add_message_header(root, recipient)
        self._add_party_list(root, artist, label)
        self._add_resource_list(root, tracks, artist)
        self._add_release_list(root, release, tracks, artist, label, territories)
        self._add_deal_list(root, release, territories)
        
        # Format and return
        return self._prettify(root)
    
    def _add_message_header(self, root: Element, recipient: str):
        """Add MessageHeader section"""
        header = SubElement(root, "MessageHeader")
        
        # Message ID
        SubElement(header, "MessageId").text = f"MSG-{uuid.uuid4()}"
        
        # Message thread ID (for updates)
        SubElement(header, "MessageThreadId").text = f"THREAD-{uuid.uuid4()}"
        
        # Creation timestamp
        SubElement(header, "MessageCreatedDateTime").text = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        # Sender
        sender = SubElement(header, "MessageSender")
        SubElement(sender, "PartyId").text = self.sender_party_id
        party_name = SubElement(sender, "PartyName")
        SubElement(party_name, "FullName").text = self.sender_name
        
        # Recipient
        rcpt = SubElement(header, "MessageRecipient")
        rcpt_name = SubElement(rcpt, "PartyName")
        SubElement(rcpt_name, "FullName").text = recipient
        
        # Message control type
        SubElement(header, "MessageControlType").text = "LiveMessage"
    
    def _add_party_list(self, root: Element, artist: Dict, label: Dict):
        """Add PartyList section with all parties"""
        party_list = SubElement(root, "PartyList")
        
        # Main Artist
        artist_party = SubElement(party_list, "Party")
        SubElement(artist_party, "PartyReference").text = f"P{artist.get('id', '1')}"
        
        party_id = SubElement(artist_party, "PartyId")
        if artist.get("isni"):
            SubElement(party_id, "ISNI").text = artist.get("isni")
        SubElement(party_id, "ProprietaryId", Namespace="DPID:" + self.sender_dpid).text = artist.get("id", "")
        
        party_name = SubElement(artist_party, "PartyName")
        SubElement(party_name, "FullName").text = artist.get("stage_name", artist.get("name", ""))
        
        # Label/Record Company
        label_party = SubElement(party_list, "Party")
        SubElement(label_party, "PartyReference").text = f"P{label.get('id', '2')}"
        
        label_id = SubElement(label_party, "PartyId")
        SubElement(label_id, "ProprietaryId", Namespace="DPID:" + self.sender_dpid).text = label.get("id", "")
        
        label_name = SubElement(label_party, "PartyName")
        SubElement(label_name, "FullName").text = label.get("name", "LabelOS")
    
    def _add_resource_list(self, root: Element, tracks: List[Dict], artist: Dict):
        """Add ResourceList section with sound recordings"""
        resource_list = SubElement(root, "ResourceList")
        
        for i, track in enumerate(tracks, 1):
            self._add_sound_recording(resource_list, track, artist, i)
    
    def _add_sound_recording(self, parent: Element, track: Dict, artist: Dict, index: int):
        """Add individual SoundRecording resource"""
        sound_rec = SubElement(parent, "SoundRecording")
        
        # Resource Reference
        SubElement(sound_rec, "SoundRecordingType").text = "MusicalWorkSoundRecording"
        
        # Identifiers
        resource_id = SubElement(sound_rec, "SoundRecordingId")
        if track.get("isrc"):
            SubElement(resource_id, "ISRC").text = track.get("isrc").replace("-", "")
        SubElement(resource_id, "ProprietaryId", Namespace="DPID:" + self.sender_dpid).text = track.get("id", "")
        
        # Resource Reference for linking
        SubElement(sound_rec, "ResourceReference").text = f"A{index}"
        
        # Title
        title_elem = SubElement(sound_rec, "ReferenceTitle")
        SubElement(title_elem, "TitleText").text = track.get("title", "")
        if track.get("version") and track.get("version") != "main":
            SubElement(title_elem, "SubTitle").text = track.get("version", "").title()
        
        # Duration (ISO 8601 format)
        if track.get("duration"):
            duration_secs = int(track.get("duration", 0))
            minutes = duration_secs // 60
            seconds = duration_secs % 60
            SubElement(sound_rec, "Duration").text = f"PT{minutes}M{seconds}S"
        
        # Details by territory
        details = SubElement(sound_rec, "SoundRecordingDetailsByTerritory")
        SubElement(details, "TerritoryCode").text = "Worldwide"
        
        # Technical details
        tech = SubElement(details, "TechnicalSoundRecordingDetails")
        tech_id = SubElement(tech, "TechnicalResourceDetailsReference").text = f"T{index}"
        
        if track.get("audio_specs"):
            specs = track.get("audio_specs", {})
            if specs.get("format"):
                SubElement(tech, "AudioCodecType").text = specs.get("format", "").upper()
            if specs.get("channels"):
                SubElement(tech, "NumberOfChannels").text = str(specs.get("channels", 2))
            if specs.get("sample_rate"):
                SubElement(tech, "SamplingRate").text = str(specs.get("sample_rate", 44100))
            if specs.get("bit_depth"):
                SubElement(tech, "BitsPerSample").text = str(specs.get("bit_depth", 16))
        
        # Parental warning
        warning = DDEXParentalWarning.EXPLICIT.value if track.get("explicit") else DDEXParentalWarning.NOT_EXPLICIT.value
        SubElement(details, "ParentalWarningType").text = warning
        
        # Display Artist
        display_artist = SubElement(details, "DisplayArtist")
        SubElement(display_artist, "PartyReference").text = f"P{artist.get('id', '1')}"
        da_name = SubElement(display_artist, "DisplayArtistName")
        SubElement(da_name, "FullName").text = artist.get("stage_name", "")
        SubElement(display_artist, "ArtistRole").text = "MainArtist"
        
        # Contributors
        if track.get("composer"):
            contrib = SubElement(details, "Contributor")
            c_name = SubElement(contrib, "PartyName")
            SubElement(c_name, "FullName").text = track.get("composer")
            SubElement(contrib, "ContributorRole").text = "Composer"
        
        if track.get("lyricist"):
            contrib = SubElement(details, "Contributor")
            c_name = SubElement(contrib, "PartyName")
            SubElement(c_name, "FullName").text = track.get("lyricist")
            SubElement(contrib, "ContributorRole").text = "Lyricist"
        
        if track.get("producer"):
            contrib = SubElement(details, "Contributor")
            c_name = SubElement(contrib, "PartyName")
            SubElement(c_name, "FullName").text = track.get("producer")
            SubElement(contrib, "ContributorRole").text = "Producer"
    
    def _add_release_list(
        self,
        root: Element,
        release: Dict,
        tracks: List[Dict],
        artist: Dict,
        label: Dict,
        territories: List[str]
    ):
        """Add ReleaseList section"""
        release_list = SubElement(root, "ReleaseList")
        release_elem = SubElement(release_list, "Release")
        
        # Release ID
        release_id = SubElement(release_elem, "ReleaseId")
        if release.get("upc"):
            SubElement(release_id, "ICPN").text = release.get("upc").replace("-", "")
        SubElement(release_id, "ProprietaryId", Namespace="DPID:" + self.sender_dpid).text = release.get("id", "")
        
        # Release Reference
        SubElement(release_elem, "ReleaseReference").text = "R0"
        
        # Title
        title = SubElement(release_elem, "ReferenceTitle")
        SubElement(title, "TitleText").text = release.get("title", "")
        
        # Release Type
        release_type = release.get("type", "single").upper()
        if release_type == "SINGLE":
            SubElement(release_elem, "ReleaseType").text = "Single"
        elif release_type == "EP":
            SubElement(release_elem, "ReleaseType").text = "EP"
        elif release_type == "ALBUM":
            SubElement(release_elem, "ReleaseType").text = "Album"
        else:
            SubElement(release_elem, "ReleaseType").text = "Single"
        
        # Release Details by Territory
        for territory in territories:
            details = SubElement(release_elem, "ReleaseDetailsByTerritory")
            SubElement(details, "TerritoryCode").text = territory
            
            # Display Artist
            display_artist = SubElement(details, "DisplayArtist")
            SubElement(display_artist, "PartyReference").text = f"P{artist.get('id', '1')}"
            da_name = SubElement(display_artist, "DisplayArtistName")
            SubElement(da_name, "FullName").text = artist.get("stage_name", "")
            SubElement(display_artist, "ArtistRole").text = "MainArtist"
            
            # Label
            label_elem = SubElement(details, "LabelName")
            SubElement(label_elem, "FullName").text = label.get("name", "LabelOS")
            
            # P Line (Phonographic Copyright)
            if release.get("p_line") or label.get("name"):
                p_line = SubElement(details, "PLine")
                SubElement(p_line, "Year").text = str(datetime.now().year)
                SubElement(p_line, "PLineText").text = f"℗ {datetime.now().year} {release.get('p_line', label.get('name', 'LabelOS'))}"
            
            # C Line (Copyright)
            if release.get("c_line") or label.get("name"):
                c_line = SubElement(details, "CLine")
                SubElement(c_line, "Year").text = str(datetime.now().year)
                SubElement(c_line, "CLineText").text = f"© {datetime.now().year} {release.get('c_line', label.get('name', 'LabelOS'))}"
            
            # Release Date
            if release.get("release_date"):
                SubElement(details, "OriginalReleaseDate").text = release.get("release_date")[:10]
            
            # Genre
            if release.get("genre"):
                genre = SubElement(details, "Genre")
                SubElement(genre, "GenreText").text = release.get("genre")
            
            # Parental Warning
            has_explicit = any(t.get("explicit") for t in tracks)
            warning = DDEXParentalWarning.EXPLICIT.value if has_explicit else DDEXParentalWarning.NOT_EXPLICIT.value
            SubElement(details, "ParentalWarningType").text = warning
        
        # Resource Group (track list)
        res_group = SubElement(release_elem, "ResourceGroup")
        SubElement(res_group, "ResourceGroupType").text = "Component"
        SubElement(res_group, "SequenceNumber").text = "1"
        
        for i, track in enumerate(tracks, 1):
            res_grp_content = SubElement(res_group, "ResourceGroupContentItem")
            SubElement(res_grp_content, "SequenceNumber").text = str(track.get("track_number", i))
            SubElement(res_grp_content, "ResourceType").text = "SoundRecording"
            SubElement(res_grp_content, "ReleaseResourceReference").text = f"A{i}"
    
    def _add_deal_list(self, root: Element, release: Dict, territories: List[str]):
        """Add DealList section with distribution terms"""
        deal_list = SubElement(root, "DealList")
        
        # Main release deal
        release_deal = SubElement(deal_list, "ReleaseDeal")
        
        # Deal reference
        deal_ref = SubElement(release_deal, "DealReleaseReference")
        deal_ref.text = "R0"
        
        # Deal terms
        deal = SubElement(release_deal, "Deal")
        
        # Territory
        for territory in territories:
            deal_terms = SubElement(deal, "DealTerms")
            
            # Commercial model
            SubElement(deal_terms, "CommercialModelType").text = "SubscriptionModel"
            
            # Usage type
            SubElement(deal_terms, "UseType").text = "OnDemandStream"
            
            # Territory
            SubElement(deal_terms, "TerritoryCode").text = territory
            
            # Price type
            SubElement(deal_terms, "PriceType").text = "Unpriced"
            
            # Validity period
            validity = SubElement(deal_terms, "ValidityPeriod")
            if release.get("release_date"):
                SubElement(validity, "StartDate").text = release.get("release_date")[:10]
        
        # Download deal
        download_deal = SubElement(deal, "DealTerms")
        SubElement(download_deal, "CommercialModelType").text = "PayAsYouGoModel"
        SubElement(download_deal, "UseType").text = "PermanentDownload"
        SubElement(download_deal, "TerritoryCode").text = "Worldwide"
    
    def _prettify(self, elem: Element) -> str:
        """Return pretty-printed XML string"""
        rough_string = tostring(elem, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        return reparsed.toprettyxml(indent="  ", encoding=None)
    
    def validate_release_data(self, release: Dict, tracks: List[Dict]) -> Dict:
        """
        Validate release data for DDEX compliance
        
        Returns:
            {
                "is_valid": bool,
                "errors": [],
                "warnings": []
            }
        """
        errors = []
        warnings = []
        
        # Release validation
        if not release.get("title"):
            errors.append("Release title is required")
        
        if not release.get("upc"):
            warnings.append("UPC/EAN is recommended for distribution")
        elif len(release.get("upc", "").replace("-", "")) not in [12, 13]:
            errors.append("Invalid UPC/EAN format (must be 12 or 13 digits)")
        
        if not release.get("release_date"):
            errors.append("Release date is required")
        
        if not release.get("type"):
            warnings.append("Release type not specified, defaulting to Single")
        
        # Track validation
        if not tracks:
            errors.append("At least one track is required")
        
        for i, track in enumerate(tracks, 1):
            if not track.get("title"):
                errors.append(f"Track {i}: title is required")
            
            if not track.get("isrc"):
                warnings.append(f"Track {i}: ISRC is highly recommended for distribution")
            elif len(track.get("isrc", "").replace("-", "")) != 12:
                errors.append(f"Track {i}: Invalid ISRC format (must be 12 characters)")
            
            if not track.get("duration"):
                warnings.append(f"Track {i}: duration not specified")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }


# Factory function
def create_ddex_generator(
    sender_name: str = "LabelOS",
    sender_dpid: str = "PADPIDA2023010301L"
) -> DDEXGenerator:
    """Create DDEX generator instance"""
    return DDEXGenerator(sender_name=sender_name, sender_dpid=sender_dpid)


# Default instance
ddex_generator = DDEXGenerator()
