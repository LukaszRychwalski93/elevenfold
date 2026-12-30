// Zapytania o słowniki (listy wyboru w filtrach) i podsumowanie bazy.
import { getJson } from "./apiClient.js";

export const getCompetitions = () => getJson("/competitions");
export const getSeasons = () => getJson("/seasons");
export const getRoles = () => getJson("/roles");
export const getDatabaseSummary = () => getJson("/summary");
