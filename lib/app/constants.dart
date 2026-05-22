class AppConstants {
  AppConstants._();

  static const String appTitle = '赛隆视创';
  static const String companyName = '苏州慧光智能科技有限公司';
  static const String appVersion = '1.3.6';
  static const String appBuildNumber = '10';
  static const String releasePlatform = 'android';
  static const String releaseChannelCode = 'lan';
  static const String updateChannel = '局域网安装包';
  static const String updateHint = '如有新版本，重新安装新的 APK 即可覆盖更新。';
  static const String authServerBaseUrl = String.fromEnvironment(
    'AUTH_SERVER_BASE_URL',
    defaultValue: 'https://api.cylonai.cn',
  );
  static const String serverBaseUrl = authServerBaseUrl;
  static const String legacyServerBaseUrl = '';
  static const String legalBaseUrl = 'https://www.cylonai.cn';
  static const String privacyPolicyUrl = '$legalBaseUrl/privacy.html';
  static const String userAgreementUrl = '$legalBaseUrl/user-agreement.html';
  static const String childrenPrivacyUrl =
      '$legalBaseUrl/children-privacy.html';
  static const String accountCancellationUrl =
      '$legalBaseUrl/account-cancellation.html';
  static const String personalizationPolicyUrl =
      '$legalBaseUrl/personalization.html';
  static const int maxImages = 3;
  static const int pollingIntervalSeconds = 3;
  static const int maxPollingTimes = 180;
  static const List<int> durations = <int>[5, 10, 20];
  static const int historyPageSize = 10;
  static const int maxSpeechSeconds = 60;
  static const int speechSampleRate = 16000;
}
