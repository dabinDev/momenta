import 'package:flutter/material.dart';
import 'package:get/get.dart';

import '../../app/constants.dart';
import '../../app/theme.dart';
import '../../shared/widgets/app_backdrop.dart';
import '../../shared/widgets/app_brand_mark.dart';
import '../../shared/widgets/legal_consent_notice.dart';
import '../../shared/widgets/large_text_field.dart';
import '../../shared/widgets/primary_button.dart';
import 'login_controller.dart';

class LoginPage extends GetView<LoginController> {
  const LoginPage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: AppBackdrop(
        primaryTint: AppTheme.primary,
        secondaryTint: AppTheme.sky,
        tertiaryTint: AppTheme.jade,
        child: SafeArea(
          child: LayoutBuilder(
            builder: (BuildContext context, BoxConstraints constraints) {
              final bool wideLayout = constraints.maxWidth >= 860;

              final Widget hero = _LoginHero(wideLayout: wideLayout);
              final Widget form = _LoginForm(controller: controller);

              return ScrollConfiguration(
                behavior:
                    ScrollConfiguration.of(context).copyWith(scrollbars: false),
                child: SingleChildScrollView(
                  physics: const BouncingScrollPhysics(),
                  padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
                  child: Center(
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(maxWidth: 980),
                      child: wideLayout
                          ? IntrinsicHeight(
                              child: Row(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: <Widget>[
                                  Expanded(child: hero),
                                  const SizedBox(width: 26),
                                  SizedBox(width: 400, child: form),
                                ],
                              ),
                            )
                          : Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: <Widget>[
                                hero,
                                const SizedBox(height: 18),
                                form,
                              ],
                            ),
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }
}

class _LoginHero extends StatelessWidget {
  const _LoginHero({required this.wideLayout});

  final bool wideLayout;

  @override
  Widget build(BuildContext context) {
    final ThemeData theme = Theme.of(context);

    return Padding(
      padding: EdgeInsets.fromLTRB(4, wideLayout ? 18 : 4, 4, 4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment:
            wideLayout ? MainAxisAlignment.center : MainAxisAlignment.start,
        children: <Widget>[
          const AppBrandMark(size: 82, radius: 24),
          const SizedBox(height: 24),
          Text(
            AppConstants.appTitle,
            style: theme.textTheme.headlineLarge?.copyWith(
              fontSize: wideLayout ? 40 : 33,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '面向高效创作的简洁视频助手',
            style: theme.textTheme.bodyLarge?.copyWith(
              color: AppTheme.muted,
            ),
          ),
          const SizedBox(height: 18),
          const Wrap(
            spacing: 10,
            runSpacing: 10,
            children: <Widget>[
              _HeroPill(label: '语音输入', tint: AppTheme.coral),
              _HeroPill(label: '一键生成', tint: AppTheme.sky),
              _HeroPill(label: '历史可查', tint: AppTheme.jade),
            ],
          ),
          if (wideLayout) const Spacer(),
        ],
      ),
    );
  }
}

class _HeroPill extends StatelessWidget {
  const _HeroPill({
    required this.label,
    required this.tint,
  });

  final String label;
  final Color tint;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
      decoration: BoxDecoration(
        color: tint.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: AppTheme.text,
              fontWeight: FontWeight.w700,
            ),
      ),
    );
  }
}

class _LoginForm extends GetView<LoginController> {
  const _LoginForm({required this.controller});

  @override
  final LoginController controller;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(22, 22, 22, 22),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(26),
      ),
      child: AutofillGroup(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: <Widget>[
            Text(
              '账号登录',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            const SizedBox(height: 18),
            LargeTextField(
              controller: controller.usernameController,
              label: '用户名',
              hintText: '请输入用户名',
              prefixIcon: Icons.person_outline_rounded,
              textInputAction: TextInputAction.next,
              autofillHints: const <String>[AutofillHints.username],
            ),
            const SizedBox(height: 14),
            LargeTextField(
              controller: controller.passwordController,
              label: '密码',
              hintText: '请输入密码',
              prefixIcon: Icons.lock_outline_rounded,
              obscureText: true,
              textInputAction: TextInputAction.done,
              autofillHints: const <String>[AutofillHints.password],
              onSubmitted: (_) => controller.submit(),
            ),
            const SizedBox(height: 14),
            LegalConsentNotice(
              agreed: controller.hasAgreedLegal,
              onChanged: controller.updateLegalAgreement,
              compact: true,
            ),
            const SizedBox(height: 16),
            Obx(
              () => PrimaryButton(
                label: controller.isSubmitting.value ? '登录中...' : '登录',
                icon: Icons.login_rounded,
                onPressed:
                    controller.isSubmitting.value ? null : controller.submit,
              ),
            ),
            const SizedBox(height: 12),
            Row(
              children: <Widget>[
                Expanded(
                  child: Text(
                    '仅限已授权账号使用',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                ),
                TextButton(
                  onPressed: controller.openForgotPassword,
                  child: const Text('忘记密码'),
                ),
              ],
            ),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(
                onPressed: controller.openRegister,
                child: const Text('注册账号'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
