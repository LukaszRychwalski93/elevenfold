// Zapytania o optymalizację składu, scenariusze i wyniki eksperymentów.
import { deleteResource, getJson, postJson } from "./apiClient.js";

export const getOptimizationMethods = () => getJson("/optimization/methods");
export const runOptimization = (settings) => postJson("/optimization/run", settings);
export const compareFormations = (settings) => postJson("/optimization/formations", settings);
export const getScenarios = () => getJson("/scenarios");
export const getScenario = (scenarioId) => getJson(`/scenarios/${scenarioId}`);
export const deleteScenario = (scenarioId) => deleteResource(`/scenarios/${scenarioId}`);
export const getLatestExperiment = () => getJson("/experiments/latest");
