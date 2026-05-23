import 'package:get_storage/get_storage.dart';

class PrivacyConsentService {
  PrivacyConsentService({GetStorage? storage})
      : _storage = storage ?? GetStorage();

  static const String _acceptedKey = 'privacy_consent_accepted';
  static const String _acceptedAtKey = 'privacy_consent_accepted_at';
  static const String _policyVersionKey = 'privacy_consent_policy_version';
  static const String policyVersion = '2026-05-23';

  final GetStorage _storage;

  bool get hasConsented => _storage.read<bool>(_acceptedKey) == true;

  Future<void> accept() async {
    await _storage.write(_acceptedKey, true);
    await _storage.write(_policyVersionKey, policyVersion);
    await _storage.write(_acceptedAtKey, DateTime.now().toIso8601String());
  }
}
