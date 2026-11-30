import { TFunction } from 'i18next'

export function tCategory(t: TFunction, category: string): string {
  const key = `cat_${category.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`
  return t(key, category)
}

export function tPayment(t: TFunction, method: string): string {
  const key = `pay_${method.toLowerCase()}`
  return t(key, method.toUpperCase())
}

export function tEvidenceStatus(t: TFunction, status: string): string {
  const key = `ev_${status.toLowerCase()}`
  return t(key, status)
}

export function tDocType(t: TFunction, docType: string): string {
  const key = `doc_${docType.toLowerCase()}`
  return t(key, docType)
}

export function tRole(t: TFunction, role: string): string {
  const key = `role_${role}`
  return t(key, role)
}
