import React from 'react'
import {
  Award,
  CircleAlert,
  LayoutDashboard,
  List,
  RadioTower,
  RefreshCw,
  ShieldCheck,
  Wrench,
} from 'lucide-react'

// Navigation ids come from the product contract (shared/product_contract.json).
const NAV_ICONS = {
  overview: LayoutDashboard,
  log: List,
  inbox: CircleAlert,
  integrity: ShieldCheck,
  qsl: Award,
  sources: RadioTower,
  tools: Wrench,
}

export function NavIcon({ id, size = 18 }) {
  const Icon = NAV_ICONS[id] || List
  return <Icon size={size} strokeWidth={2} aria-hidden="true" />
}

export function RefreshIcon({ size = 16 }) {
  return <RefreshCw size={size} strokeWidth={2} aria-hidden="true" />
}
