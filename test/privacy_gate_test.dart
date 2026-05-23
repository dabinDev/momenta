import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:get_storage/get_storage.dart';
import 'package:momenta/app/app_binding.dart';
import 'package:momenta/core/services/privacy_consent_service.dart';
import 'package:path_provider_platform_interface/path_provider_platform_interface.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    Get.reset();
    PathProviderPlatform.instance = _FakePathProviderPlatform();
    await GetStorage.init();
    await GetStorage().erase();
  });

  test('does not initialize app dependencies before privacy consent', () {
    final PrivacyConsentService consentService = PrivacyConsentService();

    expect(consentService.hasConsented, isFalse);
    expect(AppBinding.shouldInitialize(consentService), isFalse);
  });
}

class _FakePathProviderPlatform extends PathProviderPlatform {
  @override
  Future<String?> getApplicationDocumentsPath() async {
    return '.dart_tool/test_storage';
  }
}
