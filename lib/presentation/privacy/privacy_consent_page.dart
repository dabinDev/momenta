import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:get/get.dart';

import '../../app/app_binding.dart';
import '../../app/constants.dart';
import '../../app/routes.dart';
import '../../app/theme.dart';
import '../../core/services/privacy_consent_service.dart';
import '../../shared/widgets/app_backdrop.dart';
import '../../shared/widgets/app_brand_mark.dart';
import '../../shared/widgets/primary_button.dart';

class PrivacyConsentPage extends StatelessWidget {
  const PrivacyConsentPage({super.key});

  Future<void> _accept() async {
    final PrivacyConsentService consentService =
        Get.find<PrivacyConsentService>();
    await consentService.accept();
    AppBinding().dependencies();
    Get.offAllNamed(AppRoutes.launch);
  }

  @override
  Widget build(BuildContext context) {
    final ThemeData theme = Theme.of(context);

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: AppBackdrop(
        primaryTint: AppTheme.primary,
        secondaryTint: AppTheme.sky,
        tertiaryTint: AppTheme.jade,
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: Container(
                  padding: const EdgeInsets.fromLTRB(22, 22, 22, 22),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.86),
                    borderRadius: BorderRadius.circular(26),
                    border: Border.all(color: AppTheme.outlineSoft),
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      const Center(child: AppBrandMark(size: 74, radius: 22)),
                      const SizedBox(height: 18),
                      Text(
                        '欢迎使用${AppConstants.appTitle}',
                        textAlign: TextAlign.center,
                        style: theme.textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      Text(
                        '我们会在您同意后再初始化账号、网络、存储、输入框等业务能力。请先阅读并同意相关协议。',
                        textAlign: TextAlign.center,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: AppTheme.muted,
                          height: 1.55,
                        ),
                      ),
                      const SizedBox(height: 18),
                      _ConsentSummary(theme: theme),
                      const SizedBox(height: 18),
                      Wrap(
                        alignment: WrapAlignment.center,
                        spacing: 8,
                        runSpacing: 4,
                        children: <Widget>[
                          TextButton(
                            onPressed: () => _showLegalPreview(
                              context,
                              title: '用户协议',
                              paragraphs: _userAgreementPreview,
                            ),
                            child: const Text('用户协议'),
                          ),
                          TextButton(
                            onPressed: () => _showLegalPreview(
                              context,
                              title: '隐私政策',
                              paragraphs: _privacyPolicyPreview,
                            ),
                            child: const Text('隐私政策'),
                          ),
                          TextButton(
                            onPressed: () => _showLegalPreview(
                              context,
                              title: '儿童隐私政策',
                              paragraphs: _childrenPrivacyPreview,
                            ),
                            child: const Text('儿童隐私政策'),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      PrimaryButton(
                        label: '同意并继续',
                        icon: Icons.verified_user_outlined,
                        onPressed: _accept,
                      ),
                      const SizedBox(height: 10),
                      TextButton(
                        onPressed: SystemNavigator.pop,
                        child: const Text('不同意并退出'),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  void _showLegalPreview(
    BuildContext context, {
    required String title,
    required List<String> paragraphs,
  }) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (BuildContext context) {
        final ThemeData theme = Theme.of(context);

        return Container(
          margin: const EdgeInsets.fromLTRB(12, 12, 12, 12),
          padding: const EdgeInsets.fromLTRB(20, 18, 20, 20),
          constraints: BoxConstraints(
            maxHeight: MediaQuery.sizeOf(context).height * 0.82,
          ),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(24),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: <Widget>[
              Row(
                children: <Widget>[
                  Expanded(
                    child: Text(title, style: theme.textTheme.titleLarge),
                  ),
                  IconButton(
                    onPressed: Get.back,
                    icon: const Icon(Icons.close_rounded),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Expanded(
                child: SingleChildScrollView(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      for (final String paragraph in paragraphs) ...<Widget>[
                        Text(
                          paragraph,
                          style: theme.textTheme.bodyMedium?.copyWith(
                            color: AppTheme.text,
                            height: 1.65,
                          ),
                        ),
                        const SizedBox(height: 12),
                      ],
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              PrimaryButton.outline(
                label: '我已阅读',
                icon: Icons.done_rounded,
                onPressed: Get.back,
              ),
            ],
          ),
        );
      },
    );
  }
}

const List<String> _privacyPolicyPreview = <String>[
  '赛隆视创由苏州慧光智能科技有限公司运营。我们会在您点击“同意并继续”后，再初始化账号、网络、存储、输入框、剪切板检测、权限申请等业务能力。',
  '为提供注册登录、便捷创作、语音转写、图片/视频素材上传、历史记录、下载保存、积分与订单、安全风控等功能，我们可能处理用户名、邮箱、密码加密凭证、邀请码、文字内容、语音转写内容、图片/视频素材、任务记录、订单和必要日志。',
  '为保障账号安全、兼容诊断、反作弊和调起外部应用，我们可能在您同意后处理设备品牌、设备型号、系统版本、Android ID、OAID、IMEI、IMSI、GUID、设备序列号、设备MAC地址、SIM卡序列号、IP地址、网络类型、应用版本、包名、软件安装列表/已安装APP信息、运行中的进程信息和崩溃日志。',
  '当您使用复制、粘贴、邀请码、下载链接或系统输入框粘贴能力时，App 可能读取剪切板中的文本描述信息。未经您同意前，我们不会主动读取剪切板信息。',
  '麦克风、相机、相册/媒体、存储等权限只会在您使用语音输入、扫码、选择素材或保存视频等对应功能时申请；您拒绝非必要权限后，仍可使用不依赖该权限的功能。',
  '完整政策地址：https://www.cylonai.cn/privacy.html。您同意后，也可以在 App 的个人中心再次查看隐私政策、账号注销流程、个性化管理说明和儿童隐私政策。',
];

const List<String> _userAgreementPreview = <String>[
  '赛隆视创提供文字/语音输入、参考图片或视频上传、AI 视频生成、历史记录、下载保存、账号与积分管理等便捷创作服务。',
  '您应使用真实、合法、有效的信息注册和使用账号，并妥善保管账号、密码和验证码，不得转让、出租、出借账号或用于违法违规目的。',
  '您承诺上传、输入、生成、传播的内容不侵犯他人合法权益，不包含违法违规、低俗色情、暴力恐怖、欺诈、侵权、虚假信息、危害国家安全或公共利益的内容。',
  '完整协议地址：https://www.cylonai.cn/user-agreement.html。您同意后，可在 App 个人中心再次查看。',
];

const List<String> _childrenPrivacyPreview = <String>[
  '赛隆视创不是专门面向儿童的产品。未满14周岁的儿童使用本服务前，应由父母或其他监护人阅读并同意相关协议。',
  '如儿童在监护人同意下使用赛隆视创，我们可能按照隐私政策处理注册登录信息、创作内容、上传素材、语音转写内容、任务记录、设备权限相关信息和必要安全日志。',
  '监护人可以要求查询、更正、复制、删除儿童个人信息，撤回授权同意，注销儿童使用的账号，或对儿童个人信息处理提出投诉和建议。',
  '完整政策地址：https://www.cylonai.cn/children-privacy.html。儿童信息相关问题可联系 support@cylonai.cn。',
];

class _ConsentSummary extends StatelessWidget {
  const _ConsentSummary({required this.theme});

  final ThemeData theme;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
      decoration: BoxDecoration(
        color: AppTheme.surfaceSky.withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: AppTheme.sky.withValues(alpha: 0.2)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          _SummaryLine(
            theme: theme,
            text: '用于注册登录的用户名、邮箱、密码加密凭证、邀请码。',
          ),
          _SummaryLine(
            theme: theme,
            text: '用于便捷创作的文字、语音转写内容、图片/视频素材、生成任务记录。',
          ),
          _SummaryLine(
            theme: theme,
            text: '用于安全风控和兼容诊断的设备信息、网络信息、软件安装列表等。',
          ),
          _SummaryLine(
            theme: theme,
            text: '麦克风、相机、相册/媒体等权限只会在您使用对应功能时申请。',
          ),
        ],
      ),
    );
  }
}

class _SummaryLine extends StatelessWidget {
  const _SummaryLine({
    required this.theme,
    required this.text,
  });

  final ThemeData theme;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Padding(
            padding: EdgeInsets.only(top: 4),
            child: Icon(
              Icons.check_circle_outline_rounded,
              size: 17,
              color: AppTheme.primaryDeep,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: theme.textTheme.bodySmall?.copyWith(
                color: AppTheme.text,
                height: 1.5,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
