// LabelOS V3 - Cockpit Router
// Routes user to their role-specific cockpit
// NON-DESTRUCTIVE: New component, wraps existing dashboard

import { useAuth } from '../Auth';
import { SystemAdminCockpit } from './SystemAdminCockpit';
import { LabelAdminCockpit } from './LabelAdminCockpit';
import { OpsManagerCockpit } from './OpsManagerCockpit';
import { CreativeCockpit } from './CreativeCockpit';
import { ArtistCockpit } from './ArtistCockpit';
import { FinanceCockpit } from './FinanceCockpit';
import { PartnerCockpit } from './PartnerCockpit';
import './CockpitStyles.css';

// Role to cockpit mapping
const COCKPIT_MAP = {
  'SYSTEM_ADMIN': SystemAdminCockpit,
  'LABEL_ADMIN': LabelAdminCockpit,
  'OPS_MANAGER': OpsManagerCockpit,
  'CREATIVE_USER': CreativeCockpit,
  'ARTIST_USER': ArtistCockpit,
  'FINANCE_RESTRICT': FinanceCockpit,
  'PARTNER_VIEW': PartnerCockpit,
  // Legacy role mappings
  'admin': SystemAdminCockpit,
  'super_admin': SystemAdminCockpit,
  'manager': OpsManagerCockpit,
  'artist': ArtistCockpit,
  'viewer': PartnerCockpit
};

export const CockpitRouter = () => {
  const { user } = useAuth();
  
  // Get user's system role from membership or fallback to user.role
  const systemRole = user?.system_role || user?.role || 'PARTNER_VIEW';
  
  // Get the appropriate cockpit component
  const CockpitComponent = COCKPIT_MAP[systemRole] || PartnerCockpit;
  
  return <CockpitComponent user={user} />;
};

export default CockpitRouter;
