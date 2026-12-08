/**
 * Client-side form validation helpers.
 */

export function validateLoginForm({ username, password }) {
  const errors = {};
  if (!username || username.trim().length < 3) {
    errors.username = 'Username must be at least 3 characters.';
  }
  if (!password || password.length < 8) {
    errors.password = 'Password must be at least 8 characters.';
  }
  return errors;
}

export function validateVehicleForm({
  registration_number,
  vehicle_type,
  owner_name,
  owner_phone,
  owner_email,
}) {
  const errors = {};
  if (!registration_number || !registration_number.trim()) {
    errors.registration_number = 'Registration number is required.';
  } else if (registration_number.trim().length > 20) {
    errors.registration_number = 'Registration number cannot exceed 20 characters.';
  }

  if (!['car', 'bike'].includes(vehicle_type)) {
    errors.vehicle_type = 'Vehicle type must be car or bike.';
  }

  if (!owner_name || !owner_name.trim()) {
    errors.owner_name = 'Owner name is required.';
  }

  if (!owner_phone || owner_phone.trim().length < 5) {
    errors.owner_phone = 'Valid owner phone number is required.';
  }

  if (owner_email && owner_email.trim()) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(owner_email.trim())) {
      errors.owner_email = 'Enter a valid email address.';
    }
  }

  return errors;
}
