# LabelOS UI Kit — Documentation

```
Version: 1.0.0
Date: 12 février 2026
Status: STABLE
```

## Vue d'ensemble

Le UI Kit LabelOS est le système de design officiel pour l'application LabelOS.
Il fournit un langage visuel cohérent, stable et professionnel — niveau Apple.

### Philosophie

- **Dark-first**: Conçu pour le mode sombre
- **Enterprise-grade**: Professionnel, pas startup flashy
- **Accessible**: WCAG 2.1 AA compliant
- **Performant**: CSS minimal, pas de dépendances runtime
- **Typé**: TypeScript-ready (JSDoc annotations)

---

## Installation

```jsx
// Import depuis le UI Kit
import { Button, Card, Table, StatusPill } from '@/ui-kit';

// Ou import spécifique
import { Button } from '@/ui-kit/components/Button';
```

---

## Tokens de Design

Les tokens sont la source de vérité unique pour toutes les valeurs visuelles.

### Fichiers

| Fichier | Format | Usage |
|---------|--------|-------|
| `/app/design/tokens.json` | JSON | Source de vérité |
| `/app/design/tokens.css` | CSS Variables | Implémentation |

### Couleurs

```css
/* Primitives */
--color-black-950: #0B0B0D;  /* App background */
--color-black-800: #1C1C1F;  /* Surface raised */
--color-brand-primary: #00D4AA;  /* Brand accent */

/* Semantic */
--bg-app: #0B0B0D;
--bg-surface: #0F0F12;
--fg-primary: #F5F5F7;
--fg-secondary: #A1A1AA;

/* Status */
--color-status-success: #22C55E;
--color-status-warning: #F59E0B;
--color-status-error: #EF4444;
--color-status-info: #3B82F6;
```

### Spacing

```css
--space-1: 0.25rem;  /* 4px */
--space-2: 0.5rem;   /* 8px */
--space-4: 1rem;     /* 16px */
--space-6: 1.5rem;   /* 24px */
--space-8: 2rem;     /* 32px */
```

### Typography

```css
--text-xs: 0.75rem;   /* 12px */
--text-sm: 0.875rem;  /* 14px */
--text-base: 1rem;    /* 16px */
--text-lg: 1.125rem;  /* 18px */
--text-xl: 1.25rem;   /* 20px */
```

---

## Composants

### Layout

#### AppShell
Container principal avec sidebar et topbar.

```jsx
<AppShell
  topbar={<TopBar logo={...} actions={...} />}
  sidebar={<SideNav>{...}</SideNav>}
>
  {/* Page content */}
</AppShell>
```

#### PageHeader
En-tête de page avec titre, breadcrumb et actions.

```jsx
<PageHeader
  title="Artistes"
  description="Gérez votre roster d'artistes"
  breadcrumb={<Breadcrumb items={[...]} />}
  actions={<Button>Nouveau</Button>}
/>
```

#### Card
Container avec élévation.

```jsx
<Card padding="md" variant="raised">
  <CardHeader>
    <CardTitle>Titre</CardTitle>
    <CardDescription>Description</CardDescription>
  </CardHeader>
  <CardContent>...</CardContent>
  <CardFooter>...</CardFooter>
</Card>
```

---

### Forms

#### Button
Élément interactif principal.

```jsx
// Variants: primary, secondary, ghost, danger
// Sizes: sm, md, lg
<Button variant="primary" size="md" icon={<Plus />}>
  Créer
</Button>

<Button variant="danger" loading>
  Supprimer
</Button>
```

#### TextField
Champ de saisie texte.

```jsx
<TextField
  label="Email"
  type="email"
  placeholder="email@example.com"
  error="Email invalide"
  required
/>
```

#### Select
Menu déroulant.

```jsx
<Select
  label="Rôle"
  options={[
    { value: 'admin', label: 'Administrateur' },
    { value: 'user', label: 'Utilisateur' }
  ]}
/>
```

#### CurrencyField
Champ monétaire.

```jsx
<CurrencyField
  label="Budget"
  value={10000}
  onChange={setValue}
  currency="EUR"
/>
```

#### DatePicker
Sélecteur de date.

```jsx
<DatePicker
  label="Date de sortie"
  value={date}
  onChange={setDate}
  min="2024-01-01"
/>
```

---

### Data Display

#### Table
Tableau de données avec tri et sélection.

```jsx
<Table
  columns={[
    { key: 'name', label: 'Nom', sortable: true },
    { key: 'status', label: 'Statut', render: (v) => <StatusPill status={v} /> },
    { key: 'amount', label: 'Montant', align: 'right' }
  ]}
  data={items}
  sortable
  selectable
  onRowClick={handleClick}
/>
```

#### StatusPill
Badge de statut.

```jsx
// Status auto-mappé: pending, approved, completed, failed, etc.
<StatusPill status="approved" />
<StatusPill status="pending" dot />

// Custom
<StatusPill color="brand" label="VIP" />
```

#### Avatar
Avatar utilisateur.

```jsx
<Avatar src={url} name="John Doe" size="md" status="online" />

<AvatarGroup max={4}>
  <Avatar name="A" />
  <Avatar name="B" />
  <Avatar name="C" />
</AvatarGroup>
```

#### Stat
Affichage KPI.

```jsx
<Stat
  label="Revenus"
  value="€24,500"
  trend="up"
  trendLabel="+12% vs mois dernier"
  icon={<TrendingUp />}
/>
```

---

### Feedback

#### Toast
Notifications temporaires.

```jsx
// Dans un composant
const toast = useToast();

toast.success('Enregistré avec succès');
toast.error('Une erreur est survenue');
toast.warning('Attention requise');
```

#### ConfirmDialog
Dialog de confirmation.

```jsx
<ConfirmDialog
  isOpen={showConfirm}
  onClose={() => setShowConfirm(false)}
  onConfirm={handleDelete}
  title="Supprimer l'artiste ?"
  message="Cette action est irréversible."
  variant="danger"
  confirmLabel="Supprimer"
/>
```

#### Spinner
Indicateur de chargement.

```jsx
<Spinner size="md" color="brand" />
```

#### Progress
Barre de progression.

```jsx
<Progress value={65} max={100} showLabel label="Upload en cours" />
```

---

### Overlay

#### Modal
Dialog modal.

```jsx
<Modal
  isOpen={open}
  onClose={handleClose}
  title="Nouveau contrat"
  size="lg"
>
  <form>...</form>
  <ModalFooter>
    <Button variant="secondary" onClick={handleClose}>Annuler</Button>
    <Button variant="primary">Enregistrer</Button>
  </ModalFooter>
</Modal>
```

#### Dropdown
Menu contextuel.

```jsx
<Dropdown
  trigger={<Button variant="ghost" icon={<MoreHorizontal />} />}
  align="right"
>
  <DropdownItem icon={<Edit />}>Modifier</DropdownItem>
  <DropdownItem icon={<Copy />}>Dupliquer</DropdownItem>
  <DropdownDivider />
  <DropdownItem icon={<Trash />} danger>Supprimer</DropdownItem>
</Dropdown>
```

#### Tooltip
Info-bulle.

```jsx
<Tooltip content="Cliquez pour voir les détails" position="top">
  <Button variant="ghost" icon={<Info />} />
</Tooltip>
```

---

### Specialized (LabelOS)

#### ExportJobCard
Carte d'export LCX.

```jsx
<ExportJobCard
  exportId="abc-123"
  type="audit_trail"
  mode="legal_partner"
  status="completed"
  createdAt={date}
  fileCount={12}
  totalSize={45000}
  merkleRoot="sha256:abc..."
  onDownload={handleDownload}
  onVerify={handleVerify}
/>
```

#### RoleEditor
Éditeur de rôle RBAC.

```jsx
<RoleEditor
  value={user.role}
  onChange={handleRoleChange}
  roles={['LABEL_ADMIN', 'A_AND_R', 'LEGAL', 'FINANCE']}
/>

// Badge seul
<RoleBadge role="LEGAL" />
```

#### PlanCard
Carte de plan tarifaire.

```jsx
<PlanCard
  name="Pro"
  price="€99"
  period="/mois"
  description="Pour les labels établis"
  features={['Artistes illimités', 'Export LCX', 'Support prioritaire']}
  highlighted
  onSelect={handleSelect}
/>
```

---

## Hooks

### useClickOutside
Détecte les clics à l'extérieur d'un élément.

```jsx
const ref = useClickOutside(() => setOpen(false));
return <div ref={ref}>...</div>;
```

### useKeyPress
Détecte les raccourcis clavier.

```jsx
useKeyPress('Escape', handleClose);
useKeyPress('s', handleSave, { ctrl: true });
```

### useMediaQuery
Responsive design helper.

```jsx
const isMobile = !useMediaQuery('md');
const isDesktop = useMediaQuery('lg');
```

---

## Utils

### cn (classNames)
Merge conditionnel de classes.

```jsx
cn('base-class', isActive && 'active', className)
```

### Format functions
```jsx
formatDate(date)           // "12/02/2026"
formatDateTime(date)       // "12/02/2026 14:30"
formatCurrency(10000)      // "10 000 €"
formatNumber(1234.56)      // "1 234,56"
formatBytes(45000)         // "43.9 KB"
formatRelativeTime(date)   // "Il y a 5 min"
```

---

## Accessibilité

Tous les composants respectent :

- Labels et aria-* appropriés
- Navigation clavier
- Focus visible
- Contraste suffisant (WCAG AA)
- Animations réduites si prefers-reduced-motion

---

## Changelog

### v1.0.0 (2026-02-12)
- Initial release
- 30+ composants
- Tokens centralisés
- Documentation complète
