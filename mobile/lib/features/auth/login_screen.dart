import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../core/api/api_error.dart';
import '../../l10n/app_localizations.dart';
import '../../ui/theme.dart';
import '../settings/language_button.dart';
import 'auth_controller.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _form = GlobalKey<FormState>();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  bool _obscure = true;
  ApiFailure? _failure;

  @override
  void dispose() {
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy || !_form.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _failure = null;
    });
    final failure = await ref.read(authControllerProvider.notifier).login(_phone.text, _password.text);
    if (!mounted) return;
    // On success the router moves to the user's panel by itself.
    setState(() {
      _busy = false;
      _failure = failure;
    });
  }

  String _failureText(AppLocalizations t, ApiFailure f) =>
      f.message ??
      switch (f.kind) {
        ApiFailureKind.network => t.networkError,
        _ => t.unknownError,
      };

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final auth = ref.watch(authControllerProvider);
    final expired = auth is SignedOut && auth.sessionExpired && _failure == null;
    final topInset = MediaQuery.paddingOf(context).top;

    return Scaffold(
      backgroundColor: Colors.white,
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Brand header
            Container(
              padding: EdgeInsets.fromLTRB(24, topInset + 12, 16, 56),
              decoration: const BoxDecoration(gradient: Brand.headerGradient),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Align(alignment: Alignment.centerRight, child: LanguageButton(onDark: true)),
                const SizedBox(height: 20),
                Container(
                  width: 52,
                  height: 52,
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: .15),
                    borderRadius: BorderRadius.circular(15),
                    border: Border.all(color: Colors.white.withValues(alpha: .25)),
                  ),
                  child: const Icon(Icons.inventory_2_outlined, color: Colors.white, size: 26),
                ),
                const SizedBox(height: 18),
                Text(t.appTitle,
                    style: const TextStyle(color: Colors.white, fontSize: 28, fontWeight: FontWeight.w700, height: 1.2)),
                const SizedBox(height: 4),
                Text(t.loginTagline, style: TextStyle(color: Colors.white.withValues(alpha: .85), fontSize: 16)),
              ]),
            ),
            // Form sheet, overlapping the header
            Transform.translate(
              offset: const Offset(0, -28),
              child: Container(
                decoration: const BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
                ),
                padding: const EdgeInsets.fromLTRB(24, 28, 24, 24),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 420),
                    child: Form(
                      key: _form,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(t.loginTitle, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700)),
                          const SizedBox(height: 2),
                          Text(t.loginSubtitle, style: const TextStyle(fontSize: 15.5, color: Brand.mute)),
                          const SizedBox(height: 24),
                          if (_failure != null || expired)
                            _Banner(
                                key: const Key('login-error'),
                                text: expired ? t.sessionExpired : _failureText(t, _failure!)),
                          _Label(t.phoneLabel),
                          TextFormField(
                            key: const Key('phone'),
                            controller: _phone,
                            keyboardType: TextInputType.phone,
                            autofillHints: const [AutofillHints.telephoneNumber],
                            textInputAction: TextInputAction.next,
                            style: const TextStyle(fontSize: 17),
                            decoration: InputDecoration(
                                hintText: t.phoneHint, prefixIcon: const Icon(Icons.phone_iphone_rounded)),
                            validator: (v) => (v == null || v.trim().isEmpty) ? t.phoneRequired : null,
                          ),
                          const SizedBox(height: 18),
                          _Label(t.passwordLabel),
                          TextFormField(
                            key: const Key('password'),
                            controller: _password,
                            obscureText: _obscure,
                            autofillHints: const [AutofillHints.password],
                            textInputAction: TextInputAction.done,
                            onFieldSubmitted: (_) => _submit(),
                            style: const TextStyle(fontSize: 17),
                            decoration: InputDecoration(
                              prefixIcon: const Icon(Icons.lock_outline_rounded),
                              suffixIcon: IconButton(
                                tooltip: _obscure ? t.showPassword : t.hidePassword,
                                icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                                onPressed: () => setState(() => _obscure = !_obscure),
                              ),
                            ),
                            validator: (v) => (v == null || v.isEmpty) ? t.passwordRequired : null,
                          ),
                          const SizedBox(height: 28),
                          FilledButton(
                            key: const Key('login-button'),
                            onPressed: _busy ? null : _submit,
                            child: _busy
                                ? const SizedBox.square(
                                    dimension: 22, child: CircularProgressIndicator(strokeWidth: 2.5, color: Colors.white))
                                : Row(mainAxisSize: MainAxisSize.min, children: [
                                    Text(t.loginButton),
                                    const SizedBox(width: 8),
                                    const Icon(Icons.arrow_forward_rounded, size: 20),
                                  ]),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Label extends StatelessWidget {
  const _Label(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 8, left: 2),
        child: Text(text, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: Color(0xFF374151))),
      );
}

class _Banner extends StatelessWidget {
  const _Banner({super.key, required this.text});
  final String text;

  @override
  Widget build(BuildContext context) => Container(
        margin: const EdgeInsets.only(bottom: 18),
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: const Color(0xFFFEF2F2),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFFFECACA)),
        ),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Icon(Icons.error_outline_rounded, color: Color(0xFFB91C1C), size: 22),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: const TextStyle(color: Color(0xFF991B1B), fontSize: 15))),
        ]),
      );
}
