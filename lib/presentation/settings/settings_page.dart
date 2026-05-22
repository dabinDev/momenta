import 'package:flutter/material.dart';
import 'package:get/get.dart';

import '../../app/theme.dart';
import '../../core/utils/legal_url_launcher.dart';
import '../../data/models/user_profile_model.dart';
import '../../shared/widgets/app_page_scaffold.dart';
import '../../shared/widgets/primary_button.dart';
import '../../shared/widgets/section_card.dart';
import 'settings_controller.dart';

class SettingsPage extends GetView<SettingsController> {
  const SettingsPage({super.key}) : _embedded = false;

  const SettingsPage.embedded({super.key}) : _embedded = true;

  final bool _embedded;

  @override
  Widget build(BuildContext context) {
    final Widget content = RefreshIndicator(
      onRefresh: controller.refreshProfile,
      child: Obx(() {
        final UserProfileModel? user =
            controller.authController.currentUser.value;

        if (controller.isLoading.value && user == null) {
          return ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.only(top: 120),
            children: const <Widget>[
              Center(child: CircularProgressIndicator()),
            ],
          );
        }

        return ListView(
          physics: const BouncingScrollPhysics(
            parent: AlwaysScrollableScrollPhysics(),
          ),
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
          children: <Widget>[
            _ProfileHero(user: user),
            const SizedBox(height: 14),
            _BasicInfoCard(
              controller: controller,
              user: user,
            ),
            const SizedBox(height: 14),
            PrimaryButton(
              label: '退出登录',
              icon: Icons.logout_rounded,
              onPressed: controller.logout,
            ),
          ],
        );
      }),
    );

    if (_embedded) {
      return content;
    }

    return AppPageScaffold(
      title: '个人中心',
      subtitle: '账号信息与常用设置',
      accentColor: AppTheme.primary,
      child: content,
    );
  }
}

class _ProfileHero extends StatelessWidget {
  const _ProfileHero({required this.user});

  final UserProfileModel? user;

  @override
  Widget build(BuildContext context) {
    final ThemeData theme = Theme.of(context);
    final String displayName = user?.displayName.trim().isNotEmpty == true
        ? user!.displayName
        : '未登录用户';
    final String username = user?.username.trim().isNotEmpty == true
        ? '@${user!.username}'
        : '请先登录账号';

    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 4, 4, 2),
      child: Row(
        children: <Widget>[
          Container(
            width: 68,
            height: 68,
            decoration: BoxDecoration(
              color: Colors.white.withValues(alpha: 0.72),
              borderRadius: BorderRadius.circular(24),
            ),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(24),
              child: (user?.avatar.isNotEmpty ?? false)
                  ? Image.network(user!.avatar, fit: BoxFit.cover)
                  : const Icon(
                      Icons.person_rounded,
                      color: AppTheme.primary,
                      size: 34,
                    ),
            ),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text(
                  displayName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.headlineMedium,
                ),
                const SizedBox(height: 4),
                Text(
                  username,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    color: AppTheme.muted,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _BasicInfoCard extends StatelessWidget {
  const _BasicInfoCard({
    required this.controller,
    required this.user,
  });

  final SettingsController controller;
  final UserProfileModel? user;

  @override
  Widget build(BuildContext context) {
    return SectionCard(
      title: '个人基础信息',
      subtitle: '账号、积分与常用入口收纳在这里',
      icon: Icons.badge_outlined,
      accentColor: AppTheme.sky,
      child: Obx(
        () => Column(
          children: <Widget>[
            _InfoRow(
              label: '账号',
              value: user?.username.trim().isNotEmpty == true
                  ? user!.username
                  : '未设置',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '手机号',
              value:
                  user?.phone.trim().isNotEmpty == true ? user!.phone : '未设置',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            if (user?.pointsEnabled == true) ...<Widget>[
              _InfoRow(
                label: '当前积分',
                value: '${user?.pointsBalance ?? 0}',
              ),
              Divider(color: Theme.of(context).colorScheme.outlineVariant),
              _InfoRow(
                label: '视频生成',
                value: '每次 ${user?.videoGenerationCost ?? 0} 积分',
              ),
              if (user?.rechargeEnabled == true) ...<Widget>[
                Divider(color: Theme.of(context).colorScheme.outlineVariant),
                _InfoRow(
                  label: '积分充值',
                  value: _paymentLabel(user),
                  onTap: controller.openRechargeCenter,
                  trailing: '去充值',
                ),
              ],
              Divider(color: Theme.of(context).colorScheme.outlineVariant),
            ],
            _InfoRow(
              label: '我的邀请',
              value: '查看邀请码和邀请记录',
              onTap: controller.openInviteCenter,
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '版本号',
              value: controller.versionLabel,
              onTap: controller.isCheckingUpdate.value
                  ? null
                  : controller.checkForUpdates,
              trailing: controller.isCheckingUpdate.value ? '检查中...' : '检查更新',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '下载管理',
              value: controller.downloadManager.downloadingCount > 0
                  ? '正在下载 ${controller.downloadManager.downloadingCount} 项'
                  : (controller.downloadManager.completedCount > 0
                      ? '已完成 ${controller.downloadManager.completedCount} 项'
                      : '查看本地下载视频'),
              onTap: controller.openDownloadManager,
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '隐私政策',
              value: '查看个人信息处理规则',
              onTap: () => controller.openPolicy(LegalDocument.privacyPolicy),
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '用户协议',
              value: '查看服务使用条款',
              onTap: () => controller.openPolicy(LegalDocument.userAgreement),
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '账号注销',
              value: '查看注销流程和处理规则',
              onTap: () =>
                  controller.openPolicy(LegalDocument.accountCancellation),
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '个性化管理',
              value: '查看推荐与个性化说明',
              onTap: () => controller.openPolicy(LegalDocument.personalization),
              trailing: '查看',
            ),
            Divider(color: Theme.of(context).colorScheme.outlineVariant),
            _InfoRow(
              label: '儿童隐私',
              value: '查看儿童个人信息保护规则',
              onTap: () => controller.openPolicy(LegalDocument.childrenPrivacy),
              trailing: '查看',
            ),
            const SizedBox(height: 16),
            PrimaryButton.outline(
              label: '个人信息',
              icon: Icons.chevron_right_rounded,
              onPressed: controller.openProfileDetail,
            ),
          ],
        ),
      ),
    );
  }

  String _paymentLabel(UserProfileModel? user) {
    if (user == null || !user.rechargeEnabled || !user.paymentEnabled) {
      return '暂未开启';
    }
    final List<String> methods = <String>[
      if (user.wechatPayEnabled) '微信',
      if (user.alipayPayEnabled) '支付宝',
    ];
    final String methodText =
        methods.isEmpty ? '充值方式未配置' : '支持${methods.join(" / ")}充值';
    return user.newUserRechargeAvailable == true
        ? '$methodText，含新用户尝鲜包'
        : methodText;
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({
    required this.label,
    required this.value,
    this.onTap,
    this.trailing,
  });

  final String label;
  final String value;
  final VoidCallback? onTap;
  final String? trailing;

  @override
  Widget build(BuildContext context) {
    final Widget content = Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Row(
        children: <Widget>[
          SizedBox(
            width: 68,
            child: Text(
              label,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              value,
              style: Theme.of(context).textTheme.titleMedium,
            ),
          ),
          if (trailing != null) ...<Widget>[
            const SizedBox(width: 12),
            Text(
              trailing!,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: onTap != null ? AppTheme.primary : AppTheme.muted,
                    fontWeight: FontWeight.w600,
                  ),
            ),
          ],
        ],
      ),
    );

    if (onTap == null) {
      return content;
    }

    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: content,
      ),
    );
  }
}
