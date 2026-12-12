import { recordVehicleEntry } from '../services/parkingService';
import { registerVehicle } from '../services/vehicleService';

/**
 * Register a vehicle, then check it in.
 *
 * If the plate is already registered (HTTP 409) — for example because an earlier
 * attempt registered it but the check-in failed — registration is skipped and the
 * check-in goes ahead, so retrying after a failure works.
 *
 * @returns the parking entry result ({ session, ticket }).
 */
export async function registerAndCheckIn(payload) {
  try {
    await registerVehicle(payload);
  } catch (err) {
    if (err?.status !== 409) throw err;
  }
  return recordVehicleEntry(payload.registration_number);
}
