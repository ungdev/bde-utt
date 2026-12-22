import re
from pathlib import Path

PAGE_TEXTAREA_KEYS = {
    "contacts": (
        "channels_title",
        "channels_phones_label",
        "channels_emails_label",
        "delivery_title",
        "delivery_description",
        "visit_title",
        "visit_location",
        "visit_postal_address_label",
        "visit_postal_address",
        "visit_map_button",
        "contact_details_title",
        "hero_title",
        "hero_subtitle",
    ),
    "events": (
        "calendar_title",
        "calendar_description",
        "events_title",
        "hero_title",
        "hero_subtitle",
    ),
    "events/integration": ("p1", "p2"),
    "events/r2d": ("description", "hero_title", "hero_subtitle"),
    "events/sdf": (
        "description",
        "description_second",
        "hero_title",
        "hero_subtitle",
    ),
    "home": (
        "calendar_button",
        "calendar_description",
        "calendar_header",
        "calendar_link",
        "services_focus_title",
        "services_more_button",
    ),
    "membership": (
        "quote_intro",
        "quote_with_membership",
        "quote_without_membership",
        "whatfor_item_1",
        "whatfor_item_2",
        "whatfor_item_3",
        "whatfor_title",
        "benefit_clubs_description",
        "benefit_clubs_title",
        "benefit_discounts_description",
        "benefit_discounts_title",
        "benefit_services_description",
        "benefit_services_title",
        "benefits_description",
        "benefits_title",
        "cta_description",
        "cta_title",
        "hero_subtitle",
        "hero_title",
        "in_person_step_1_description",
        "in_person_step_1_title",
        "in_person_step_2_description",
        "in_person_step_2_title",
        "in_person_title",
        "online_step_1_button",
        "online_step_1_description",
        "online_step_1_title",
        "online_step_2_description",
        "online_step_2_title",
        "online_title",
        "scholarship_description",
        "scholarship_title",
        "why_description",
        "why_title",
    ),
    "partners": (
        "why_header",
        "why_left_content",
        "why_left_title",
        "why_right_content",
        "why_right_title",
        "cta_description",
        "cta_title",
        "partners_title",
        "why_title",
    ),
    "services": ("hero_subtitle", "hero_title", "services_title"),
    "services/campus": ("hero_subtitle", "hero_title"),
    "services/clubs": (
        "hero_subtitle",
        "hero_title",
        "ticket_subject",
        "ticket_title",
        "useful_emails_title",
        "description",
        "commission_contacts",
    ),
    "services/communication": ("hero_subtitle", "hero_title", "description"),
    "services/foyer": (
        "prices_description",
        "prices_title",
        "about_description",
        "about_title",
        "bar_description",
        "bar_title",
        "closing_time",
        "hero_subtitle",
        "hero_title",
        "hours_description",
        "hours_title",
        "music_description",
        "music_title",
        "opening_time",
        "pastries_description",
        "pastries_title",
    ),
    "services/loan": (
        "description_1",
        "description_2",
        "description_3",
        "hero_subtitle",
        "hero_title",
        "ticket_subject",
        "ticket_title",
    ),
    "services/tickets": (
        "account_access_title",
        "account_step_1_button",
        "account_step_2_description",
        "account_step_2_title",
        "account_step_3_description",
        "account_step_3_title",
        "account_step_4_description",
        "account_step_4_title",
        "cest_quoi",
        "create_step_1_description",
        "create_step_1_title",
        "create_step_2_description",
        "create_step_2_title",
        "create_step_3_description",
        "create_step_3_title",
        "create_step_4_description",
        "create_step_4_title",
        "create_step_5_description",
        "create_step_5_title",
        "create_step_6_description",
        "create_step_6_title",
        "create_step_7_description",
        "create_step_7_title",
        "create_ticket_title",
        "sia_account_title",
        "sia_step_1_button",
        "sia_step_2_description",
        "sia_step_2_title",
        "sia_step_3_description",
        "sia_step_3_title",
        "ticket_category_deadline_1",
        "ticket_category_deadline_2",
        "ticket_category_deadline_3",
        "ticket_category_deadline_4",
        "ticket_category_deadline_5",
        "ticket_category_description_1",
        "ticket_category_description_2",
        "ticket_category_description_3",
        "ticket_category_description_4",
        "ticket_category_description_5",
        "ticket_category_title_1",
        "ticket_category_title_2",
        "ticket_category_title_3",
        "ticket_category_title_4",
        "ticket_category_title_5",
        "ticket_deadline_label",
        "ticket_mandatory_label",
        "ticket_types_title",
        "what_is_title",
    ),
    "services/treasury": (
        "hero_subtitle",
        "hero_title",
        "ticket_subject",
        "ticket_title",
        "description",
    ),
    "services/zeshop": (
        "description_1",
        "description_2",
        "hero_subtitle",
        "hero_title",
    ),
    "members": (),
    "members/board": (),
}

SHARED_TEXTAREA_KEYS = ("cta_title", "cta_description", "cta_button")

TICKET_CARD_TEXTAREA_KEYS = (
    "ticket_description",
    "ticket_description_suffix",
    "ticket_button",
    "ticket_login_title",
    "ticket_login_description",
    "ticket_login_link",
    "ticket_help_button",
)

DOCUMENT_TEXTAREA_CONTENTS = {
    ("events/integration", "p1"): (
        "L’Intégration, c’est deux semaines de rencontres, d’activités et de fête, "
        "portées par plus de 130 organisateurs, pour accueillir les nouveaux et leur "
        "faire vivre leurs premiers grands souvenirs étudiants."
    ),
    ("events/integration", "p2"): (
        "En 2025, l’Intégration s’est déroulée sur deux semaines, avec pour point "
        "d’orgue le Weekend d’Intégration. Son objectif principal était d’accueillir "
        "les nouveaux étudiants et de leur permettre de découvrir pleinement la vie "
        "associative et le BDE. Durant ces deux semaines, ils ont pu participer à des "
        "activités variées, à la fois ludiques et collaboratives, pour créer des liens "
        "dès le départ.<br><br>Pour que tout se passe au mieux, plus de 130 "
        "organisateurs étaient mobilisés dans différentes commissions. Chaque équipe "
        "avait un rôle précis : animer les activités, gérer la communication, créer "
        "l’identité visuelle, assurer la sécurité ou encore organiser des défis et "
        "moments de cohésion. Cette organisation permettait à chacun de s’impliquer "
        "et de profiter de l’intégration dans les meilleures conditions.<br><br>"
        "L’événement a été pensé pour mêler convivialité, challenge et découverte. "
        "Les nouveaux ont pu rencontrer d’autres étudiants, se dépasser lors de "
        "défis, profiter d’activités détente et participer à des moments festifs "
        "inoubliables. L’implication de tous les organisateurs et la cohésion des "
        "équipes ont fait de l’intégration une expérience unique, mémorable et pleine "
        "d’énergie pour chacun."
    ),
    (
        "services/foyer",
        "about_description",
    ): (
        "Le Foyer étudiant du BDE UTT est un espace détente situé dans le bâtiment N, "
        "où les étudiants peuvent se détendre entre les cours et profiter d’un espace "
        "convivial. L’espace est accessible à tous les étudiants de l’UTT. L’achat de "
        "snacks et de boissons non alcoolisées est réservé aux cotisants du BDE ; les "
        "non-cotisants peuvent acheter des cafés à un tarif légèrement "
        "supérieur.<br><br>Tenu par des étudiants bénévoles, il est animé chaque jour "
        "par des permanenciers qui assurent le bar et peuvent promouvoir leurs clubs "
        "ou organiser des activités en soirée comme des afterworks ou barcamps. Les "
        "responsables de la commission Foyer gèrent les stocks, tandis que le Bureau "
        "du BDE gère le calendrier et les demandes d’occupation pour les événements "
        "des clubs et associations."
    ),
    (
        "services/clubs",
        "hero_subtitle",
    ): (
        "La commission Club & Associations fait le lien entre l’administration, les "
        "clubs et les étudiants, et accompagne l’organisation d’événements pour "
        "dynamiser la vie étudiante."
    ),
    (
        "services/clubs",
        "description",
    ): (
        "La commission Club & Associations joue un rôle central dans la structuration "
        "et le dynamisme de la vie étudiante. Elle agit comme un intermédiaire entre "
        "l’administration et les clubs et associations (C&A), facilitant la "
        "communication et la coordination. Elle aide les étudiants à découvrir "
        "l’offre associative, favorise les collaborations entre associations et "
        "accompagne les C&A avec des outils, des conseils et un soutien "
        "organisationnel pour créer des événements de qualité."
    ),
    (
        "services/clubs",
        "commission_contacts",
    ): (
        "Pour contacter la commission Club & Associations : "
        '<a href="mailto:bde-clubasso@utt.fr">bde-clubasso@utt.fr</a> et '
        '<a href="mailto:assos@utt.fr">assos@utt.fr</a>.'
    ),
    (
        "services/communication",
        "hero_subtitle",
    ): (
        "La communication du BDE informe les étudiants sur ses actions, valorise les "
        "initiatives étudiantes et relaie les événements et activités via différents "
        "supports."
    ),
    (
        "services/communication",
        "description",
    ): (
        "La communication du BDE tient les étudiants informés des actions menées, "
        "des avantages dont ils bénéficient et des événements organisés tout au long "
        "de l’année. Elle met en avant les soirées et activités de la team event, "
        "valorise les clubs et associations sur les réseaux sociaux et par courriel, "
        "et publie notamment les récapitulatifs Act’UTT sur Instagram."
    ),
    (
        "services/treasury",
        "hero_subtitle",
    ): (
        "La trésorerie du BDE gère les finances, accompagne les démarches "
        "administratives des clubs et veille à la bonne santé financière de "
        "l’association."
    ),
    (
        "services/treasury",
        "description",
    ): (
        "La trésorerie assure la gestion financière globale du BDE, traite les "
        "factures et devis et répond aux besoins liés aux événements, comme les "
        "demandes ou prêts de TPE. Elle suit également les budgets des clubs et "
        "veille à une répartition cohérente des ressources afin de soutenir les "
        "initiatives étudiantes."
    ),
    (
        "services/zeshop",
        "hero_subtitle",
    ): (
        "Le Zeshop propose aux étudiants cotisants des fournitures essentielles à "
        "prix coûtant, vendues au Rideau pendant les permanences, et reste ouvert à "
        "toute suggestion pour enrichir son offre."
    ),
    (
        "events/r2d",
        "hero_subtitle",
    ): (
        "La R2D, organisée par le BDE UTT, est la soirée de fin d’études qui rassemble "
        "les diplômés de l’UTT pour célébrer ensemble la clôture de leur parcours dans "
        "un cadre festif et encadré par une équipe étudiante."
    ),
    (
        "events/sdf",
        "hero_subtitle",
    ): (
        "Les SDF sont des soirées de fin de semestre où les UTTiens se retrouvent "
        "après les finaux pour décompresser, faire la fête ensemble et profiter "
        "d’animations fun avant de se quitter."
    ),
    (
        "home",
        "calendar_header",
    ): "Calendrier Associatif",
    (
        "home",
        "calendar_button",
    ): "Découvrir le calendrier",
    (
        "home",
        "calendar_link",
    ): "Voir tous les événements",
    (
        "home",
        "calendar_description",
    ): "Tous les événements de la vie étudiante en un coup d’œil.",
    (
        "partners",
        "why_header",
    ): (
        "Les partenariats permettent au BDE de proposer des avantages aux étudiants "
        "et de soutenir la vie étudiante."
    ),
    (
        "partners",
        "why_left_title",
    ): "Des avantages pour les adhérents",
    (
        "partners",
        "why_left_content",
    ): (
        "La cotisation donne accès à des tarifs réduits sur des soirées, des "
        "événements et des opérations partenaires."
    ),
    (
        "partners",
        "why_right_title",
    ): "Des partenaires variés",
    (
        "partners",
        "why_right_content",
    ): (
        "Le BDE référence notamment Boucherie Moderne, Musikall, Revolut, Anousti "
        "Fast Food, les Vergers de Saint-Julien, Club Café et Rougier & Plé."
    ),
    (
        "services/campus",
        "hero_subtitle",
    ): (
        "Retrouvez ici les informations sur l’animation du campus et la vie étudiante "
        "à l’UTT."
    ),
    (
        "services/tickets",
        "cest_quoi",
    ): (
        "La plateforme de tickets centralise les demandes adressées aux services du "
        "BDE. Choisissez le groupe correspondant à votre besoin, ajoutez les "
        "informations utiles et suivez les échanges jusqu’au traitement de votre "
        "demande."
    ),
    (
        "services/tickets",
        "ticket_category_title_1",
    ): "Organisation d’un événement",
    (
        "services/tickets",
        "ticket_category_description_1",
    ): (
        "Décrivez votre projet et les besoins des services concernés afin que les "
        "demandes liées à l’événement puissent être préparées."
    ),
    (
        "services/tickets",
        "ticket_category_deadline_1",
    ): "À déposer suffisamment tôt pour préparer l’événement.",
    (
        "services/tickets",
        "ticket_category_title_2",
    ): "Prêt de matériel",
    (
        "services/tickets",
        "ticket_category_description_2",
    ): (
        "Indiquez le matériel souhaité, la période et le lieu. Une caution peut être "
        "demandée selon le matériel et le statut cotisant."
    ),
    (
        "services/tickets",
        "ticket_category_deadline_2",
    ): "À confirmer avec la commission Logistique.",
    (
        "services/tickets",
        "ticket_category_title_3",
    ): "Demande de trésorerie",
    (
        "services/tickets",
        "ticket_category_description_3",
    ): (
        "Ajoutez les informations utiles concernant une facture, un devis, un budget "
        "ou un besoin de paiement lié à votre association."
    ),
    (
        "services/tickets",
        "ticket_category_deadline_3",
    ): "À confirmer selon la demande.",
    (
        "services/tickets",
        "ticket_category_title_4",
    ): "Accompagnement d’un club ou d’une association",
    (
        "services/tickets",
        "ticket_category_description_4",
    ): (
        "Précisez l’association concernée et votre démarche pour orienter la demande "
        "vers la commission Clubs & Associations."
    ),
    (
        "services/tickets",
        "ticket_category_deadline_4",
    ): "Variable selon la démarche.",
    (
        "services/tickets",
        "ticket_category_title_5",
    ): "Autre demande au BDE",
    (
        "services/tickets",
        "ticket_category_description_5",
    ): (
        "Décrivez clairement votre besoin et ajoutez les pièces utiles pour que votre "
        "demande soit transmise au service compétent."
    ),
    (
        "services/tickets",
        "ticket_category_deadline_5",
    ): "À préciser par le service concerné.",
}

for page_path, keys in tuple(PAGE_TEXTAREA_KEYS.items()):
    PAGE_TEXTAREA_KEYS[page_path] = tuple(
        dict.fromkeys(
            (*keys, *SHARED_TEXTAREA_KEYS)
            + (
                TICKET_CARD_TEXTAREA_KEYS
                if page_path in {"services/clubs", "services/loan", "services/treasury"}
                else ()
            )
        )
    )


_TEMPLATE_DEFAULT_PATTERN = re.compile(
    r'content\.([A-Za-z0-9_]+)\|default:"((?:\\.|[^"])*)"'
)
_SHARED_CTA_DEFAULTS = {
    "cta_title": "Une question ? Besoin d'informations ?",
    "cta_description": (
        "Notre équipe est là pour vous accompagner. N'hésitez pas à nous contacter, "
        "nous serons ravis de vous répondre !"
    ),
    "cta_button": "Nous Contacter",
}


def _template_page_path(template_path, template_root):
    parts = template_path.relative_to(template_root).parts
    if parts[0] in {"contacts", "home", "membership", "partners"}:
        return parts[0]
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0]


def _load_template_defaults():
    template_root = Path(__file__).resolve().parent.parent / "showcase" / "templates"
    defaults = {
        (page_path, key): value
        for page_path, keys in PAGE_TEXTAREA_KEYS.items()
        for key, value in _SHARED_CTA_DEFAULTS.items()
        if key in keys
    }

    for template_path in template_root.rglob("*.html"):
        page_path = _template_page_path(template_path, template_root)
        if page_path not in PAGE_TEXTAREA_KEYS:
            continue
        for key, value in _TEMPLATE_DEFAULT_PATTERN.findall(
            template_path.read_text(encoding="utf-8")
        ):
            if key in PAGE_TEXTAREA_KEYS[page_path]:
                defaults[(page_path, key)] = value.replace(r"\"", '"')

    ticket_template = (
        Path(__file__).resolve().parent.parent
        / "templates"
        / "partials"
        / "cards"
        / "tickets.html"
    )
    ticket_defaults = _TEMPLATE_DEFAULT_PATTERN.findall(
        ticket_template.read_text(encoding="utf-8")
    )
    for page_path in ("services/clubs", "services/loan", "services/treasury"):
        for key, value in ticket_defaults:
            if key in PAGE_TEXTAREA_KEYS[page_path]:
                defaults[(page_path, key)] = value.replace(r"\"", '"')

    return defaults


DEFAULT_TEXTAREA_CONTENTS = _load_template_defaults()
DEFAULT_TEXTAREA_CONTENTS.update(DOCUMENT_TEXTAREA_CONTENTS)
