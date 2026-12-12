/// DRF serializes every DecimalField as a JSON STRING by default
/// (COERCE_DECIMAL_TO_STRING is not overridden in this backend), e.g.
/// "20.00" rather than 20.00. Casting such a value `as num?` throws at
/// runtime the moment it is non-null, so every decimal-backed field
/// (dosage_amount, per_acre_amount, soil_*, farm_size, gps_*, ML
/// confidence / dosage_factor) must be read through this helper.
double? parseFlexibleDouble(dynamic value) {
  if (value == null) return null;
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value);
  return null;
}
