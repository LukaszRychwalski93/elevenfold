// Zapytania o oceny zawodników (model oceny – rozdział 3.4.2).
import { getJson } from "./apiClient.js";

export const getRatingModel = () => getJson("/rating-model");
export const getPlayerRatings = (playerId) => getJson(`/players/${playerId}/ratings`);
export const getRatingRanking = (filters) => getJson("/ratings", filters);
export const comparePlayerSeasons = (playerSeasonIds) =>
  getJson("/comparison", { player_season_ids: playerSeasonIds.join(",") });
