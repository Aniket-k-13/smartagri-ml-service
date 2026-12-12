import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Back arrow for every AppBar. Pops if there is a page to go back to,
/// otherwise falls back to [fallbackRoute] (so it never dead-ends).
class AppBackButton extends StatelessWidget {
  final String fallbackRoute;
  final VoidCallback? onPressed;
  final Color? color;

  const AppBackButton({
    super.key,
    this.fallbackRoute = '/home',
    this.onPressed,
    this.color,
  });

  @override
  Widget build(BuildContext context) {
    return IconButton(
      icon: const Icon(Icons.arrow_back),
      color: color,
      tooltip: 'Back',
      onPressed: onPressed ??
          () {
            if (context.canPop()) {
              context.pop();
            } else {
              context.go(fallbackRoute);
            }
          },
    );
  }
}
