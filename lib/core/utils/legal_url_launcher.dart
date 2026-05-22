import 'package:url_launcher/url_launcher.dart';

import '../../app/constants.dart';
import 'snackbar_helper.dart';

enum LegalDocument {
  userAgreement,
  privacyPolicy,
  childrenPrivacy,
  accountCancellation,
  personalization,
}

extension LegalDocumentLabel on LegalDocument {
  String get label {
    switch (this) {
      case LegalDocument.userAgreement:
        return '用户协议';
      case LegalDocument.privacyPolicy:
        return '隐私政策';
      case LegalDocument.childrenPrivacy:
        return '儿童隐私政策';
      case LegalDocument.accountCancellation:
        return '账号注销';
      case LegalDocument.personalization:
        return '个性化管理';
    }
  }

  String get url {
    switch (this) {
      case LegalDocument.userAgreement:
        return AppConstants.userAgreementUrl;
      case LegalDocument.privacyPolicy:
        return AppConstants.privacyPolicyUrl;
      case LegalDocument.childrenPrivacy:
        return AppConstants.childrenPrivacyUrl;
      case LegalDocument.accountCancellation:
        return AppConstants.accountCancellationUrl;
      case LegalDocument.personalization:
        return AppConstants.personalizationPolicyUrl;
    }
  }
}

Future<void> openLegalDocument(LegalDocument document) async {
  final Uri uri = Uri.parse(document.url);
  try {
    final bool launched = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
    );
    if (!launched) {
      SnackbarHelper.error('无法打开${document.label}，请稍后重试');
    }
  } catch (_) {
    SnackbarHelper.error('打开${document.label}失败，请稍后重试');
  }
}
