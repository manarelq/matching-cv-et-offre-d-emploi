import { OFFER_STATUS_LABELS, STATUS_LABELS } from "../utils.js";

export function StatusBadge({ status }) {
  return <span className={`badge badge-${status}`}>{STATUS_LABELS[status] || status}</span>;
}

export function OfferBadge({ status }) {
  return <span className={`badge badge-offer-${status}`}>{OFFER_STATUS_LABELS[status] || status}</span>;
}
