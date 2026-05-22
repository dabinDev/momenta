import 'package:flutter/material.dart';
import 'package:get/get.dart';

import '../../app/theme.dart';
import '../../core/utils/legal_url_launcher.dart';

class LegalConsentNotice extends StatelessWidget {
  const LegalConsentNotice({
    super.key,
    required this.agreed,
    required this.onChanged,
    this.compact = false,
  });

  final RxBool agreed;
  final ValueChanged<bool> onChanged;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final ThemeData theme = Theme.of(context);

    return Obx(
      () => Container(
        padding:
            EdgeInsets.fromLTRB(10, compact ? 8 : 10, 12, compact ? 8 : 10),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.66),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: AppTheme.outlineSoft,
          ),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            SizedBox(
              width: 34,
              height: 34,
              child: Checkbox(
                value: agreed.value,
                onChanged: (bool? value) => onChanged(value ?? false),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(5),
                ),
              ),
            ),
            const SizedBox(width: 6),
            Expanded(
              child: Wrap(
                crossAxisAlignment: WrapCrossAlignment.center,
                children: <Widget>[
                  Text(
                    '我已阅读并同意',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: AppTheme.muted,
                      height: 1.55,
                    ),
                  ),
                  const _InlineLegalLink(
                    text: '《用户协议》',
                    document: LegalDocument.userAgreement,
                  ),
                  Text(
                    '和',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: AppTheme.muted,
                      height: 1.55,
                    ),
                  ),
                  const _InlineLegalLink(
                    text: '《隐私政策》',
                    document: LegalDocument.privacyPolicy,
                  ),
                  Text(
                    '，并知晓未成年人/儿童相关规则见',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: AppTheme.muted,
                      height: 1.55,
                    ),
                  ),
                  const _InlineLegalLink(
                    text: '《儿童隐私政策》',
                    document: LegalDocument.childrenPrivacy,
                  ),
                  Text(
                    '。',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: AppTheme.muted,
                      height: 1.55,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _InlineLegalLink extends StatelessWidget {
  const _InlineLegalLink({
    required this.text,
    required this.document,
  });

  final String text;
  final LegalDocument document;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(4),
      onTap: () => openLegalDocument(document),
      child: Text(
        text,
        style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: AppTheme.primaryDeep,
              fontWeight: FontWeight.w800,
              height: 1.55,
            ),
      ),
    );
  }
}
