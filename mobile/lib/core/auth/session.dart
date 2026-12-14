/// Roles as the server sends them. The role decides which panel opens.
enum Role {
  owner('OWNER'),
  admin('ADMIN'),
  sr('SR'),
  delivery('DELIVERY'),
  accountant('ACCOUNTANT');

  const Role(this.code);
  final String code;

  static Role fromCode(String code) =>
      Role.values.firstWhere((r) => r.code == code, orElse: () => throw FormatException('Unknown role: $code'));

  /// Field staff get the field panel (routes, orders); everyone else the office panel.
  bool get isField => this == Role.sr || this == Role.delivery;
}

class AppUser {
  const AppUser({
    required this.id,
    required this.phone,
    required this.name,
    required this.role,
    required this.roleLabel,
    required this.tenantId,
    required this.tenantName,
  });

  final int id;
  final String phone;
  final String name;
  final Role role;
  final String roleLabel; // localised by the server
  final int tenantId;
  final String tenantName;

  factory AppUser.fromJson(Map<String, dynamic> j) => AppUser(
        id: j['id'] as int,
        phone: j['phone'] as String,
        name: j['name'] as String? ?? '',
        role: Role.fromCode(j['role'] as String),
        roleLabel: j['role_label'] as String? ?? j['role'] as String,
        tenantId: (j['tenant'] as Map<String, dynamic>)['id'] as int,
        tenantName: (j['tenant'] as Map<String, dynamic>)['name'] as String,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'phone': phone,
        'name': name,
        'role': role.code,
        'role_label': roleLabel,
        'tenant': {'id': tenantId, 'name': tenantName},
      };
}

class Session {
  const Session({required this.access, required this.refresh, required this.user});

  final String access;
  final String refresh;
  final AppUser user;

  Session copyWith({String? access, String? refresh, AppUser? user}) =>
      Session(access: access ?? this.access, refresh: refresh ?? this.refresh, user: user ?? this.user);

  factory Session.fromJson(Map<String, dynamic> j) => Session(
        access: j['access'] as String,
        refresh: j['refresh'] as String,
        user: AppUser.fromJson(j['user'] as Map<String, dynamic>),
      );

  Map<String, dynamic> toJson() => {'access': access, 'refresh': refresh, 'user': user.toJson()};
}
