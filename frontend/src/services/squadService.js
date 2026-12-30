// Zapytania o formacje i skład klubu.
import { getJson } from "./apiClient.js";

export const getFormations = () => getJson("/formations");
export const getClubs = (seasonId) => getJson("/clubs", { season_id: seasonId });
export const getClubSquad = (clubId, seasonId, formationName) =>
  getJson(`/clubs/${clubId}/squad`, { season_id: seasonId, formation_name: formationName });
export const getSlotUpgrades = (clubId, seasonId, formationName, slotNumber, budgetEur, limit = 5) =>
  getJson(`/clubs/${clubId}/upgrades`, { season_id: seasonId, formation_name: formationName, slot_number: slotNumber,
    budget_eur: budgetEur, limit });
export const getClubNews = (clubId, seasonId, formationName) =>
  getJson(`/clubs/${clubId}/news`, { season_id: seasonId, formation_name: formationName });
export const getClubOverview = (clubId, seasonId, formationName, budgetEur = 50_000_000) =>
  getJson(`/clubs/${clubId}/overview`, { season_id: seasonId, formation_name: formationName, budget_eur: budgetEur });
