// Zapytania o zawodników.
import { getJson } from "./apiClient.js";

export const searchPlayers = (filters) => getJson("/players", filters);
export const getPlayerProfile = (playerId) => getJson(`/players/${playerId}`);
export const getPlayerStatistics = (playerId, seasonId) =>
  getJson(`/players/${playerId}/statistics`, { season_id: seasonId });
