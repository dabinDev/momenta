import 'package:flutter/material.dart';
import 'package:get/get.dart';
import 'package:get_storage/get_storage.dart';

import 'app/app_binding.dart';
import 'app/constants.dart';
import 'app/routes.dart';
import 'app/theme.dart';
import 'core/services/privacy_consent_service.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await GetStorage.init();
  final PrivacyConsentService privacyConsentService = PrivacyConsentService();
  Get.put<PrivacyConsentService>(privacyConsentService, permanent: true);
  final bool canInitializeApp =
      AppBinding.shouldInitialize(privacyConsentService);
  runApp(
    SilverVideoAssistantApp(
      initialRoute:
          canInitializeApp ? AppRoutes.launch : AppRoutes.privacyConsent,
      initialBinding: canInitializeApp ? AppBinding() : null,
    ),
  );
}

class SilverVideoAssistantApp extends StatelessWidget {
  const SilverVideoAssistantApp({
    super.key,
    required this.initialRoute,
    this.initialBinding,
  });

  final String initialRoute;
  final Bindings? initialBinding;

  @override
  Widget build(BuildContext context) {
    return GetMaterialApp(
      title: AppConstants.appTitle,
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      initialBinding: initialBinding,
      initialRoute: initialRoute,
      getPages: AppPages.pages,
    );
  }
}
