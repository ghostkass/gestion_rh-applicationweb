"""
HR Management Web Application
=============================

This Flask application implements a human resources management system
using a modern dashboard layout inspired by the provided design. It
features a vertical navigation bar, a dark-themed interface, and
interactive charts powered by Chart.js. The application stores data
locally in a SQLite database and provides pages for managing agents
(employees), leave requests, HR events, and a dashboard summarizing
key metrics.

To run the application locally:

    pip install flask flask_sqlalchemy
    python app.py

Then navigate to http://localhost:5000 in your browser. When you're
ready to package it as a desktop app, you can wrap it using tools
like PyInstaller or pywebview (see README.md for guidance).
"""

from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

# Initialise Flask app
app = Flask(__name__)
app.secret_key = "secret-key-for-session"

# Configure database (SQLite)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hr.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


class Agent(db.Model):
    """Model representing an employee (agent)."""
    id = db.Column(db.Integer, primary_key=True)
    matricule = db.Column(db.String(50), unique=True, nullable=False)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    date_naissance = db.Column(db.Date, nullable=False)
    sexe = db.Column(db.String(10))
    adresse = db.Column(db.String(255))
    telephone = db.Column(db.String(50))
    email = db.Column(db.String(100))
    situation_matrimoniale = db.Column(db.String(50))
    nombre_enfants = db.Column(db.Integer)
    nationalite = db.Column(db.String(50))
    date_embauche = db.Column(db.Date, nullable=False)
    poste_actuel = db.Column(db.String(100))
    service = db.Column(db.String(100))
    fonction = db.Column(db.String(100))
    type_contrat = db.Column(db.String(50))
    statut = db.Column(db.String(50))
    salaire_base = db.Column(db.Float)
    primes = db.Column(db.Float)
    indemnites = db.Column(db.Float)
    date_fin_contrat = db.Column(db.Date, nullable=True)
    solde_conges = db.Column(db.Float, default=0)


class Conge(db.Model):
    """Model representing a leave request."""
    id = db.Column(db.Integer, primary_key=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('agent.id'), nullable=False)
    type_conge = db.Column(db.String(50), nullable=False)
    date_debut = db.Column(db.Date, nullable=False)
    date_fin = db.Column(db.Date, nullable=False)
    etat = db.Column(db.String(50), default="En cours")
    agent = db.relationship('Agent', backref=db.backref('conges', lazy=True))


class EvenementRH(db.Model):
    """Model representing HR events like formation, promotion, etc."""
    id = db.Column(db.Integer, primary_key=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('agent.id'), nullable=False)
    date_evenement = db.Column(db.Date, nullable=False)
    type_evenement = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(255))
    agent = db.relationship('Agent', backref=db.backref('evenements', lazy=True))


# Dropdown choices for forms
SITUATIONS = [
    'Célibataire',
    'Marié(e)',
    'Divorcé(e)',
    'Veuf/Veuve',
]

SERVICES = [
    'Ressources Humaines',
    'Finances',
    'Logistique',
    'Informatique',
    'Marketing',
    'Production',
]

# Helper functions
def calcul_age(date_naissance: date) -> int:
    """Calculate age in years based on a birth date."""
    today = date.today()
    return today.year - date_naissance.year - ((today.month, today.day) < (date_naissance.month, date_naissance.day))


def calcul_anciennete(date_embauche: date) -> int:
    """Calculate seniority (years) based on hire date."""
    today = date.today()
    return today.year - date_embauche.year - ((today.month, today.day) < (date_embauche.month, date_embauche.day))


# Routes
@app.route('/')
def dashboard():
    """Dashboard page summarizing HR data with charts."""
    # Statistics
    total_agents = Agent.query.count()
    # Age and seniority lists for overall averages
    all_agents = Agent.query.all()
    ages = [calcul_age(agent.date_naissance) for agent in all_agents] if all_agents else []
    anciennetes = [calcul_anciennete(agent.date_embauche) for agent in all_agents] if all_agents else []
    age_moyen = round(sum(ages) / len(ages), 1) if ages else 0
    anciennete_moyenne = round(sum(anciennetes) / len(anciennetes), 1) if anciennetes else 0
    # Average base salary
    salaires = [agent.salaire_base for agent in all_agents if agent.salaire_base is not None]
    salaire_moyen = round(sum(salaires) / len(salaires), 2) if salaires else 0

    # Service statistics: count, age avg, seniority avg, salary avg
    service_stats = []
    services = db.session.query(Agent.service).distinct().all()
    for (service_name,) in services:
        if not service_name:
            continue
        agents_service = Agent.query.filter_by(service=service_name).all()
        count = len(agents_service)
        if count == 0:
            continue
        ages_s = [calcul_age(a.date_naissance) for a in agents_service]
        ancien_s = [calcul_anciennete(a.date_embauche) for a in agents_service]
        sal_s = [a.salaire_base for a in agents_service if a.salaire_base is not None]
        age_avg = round(sum(ages_s) / len(ages_s), 1) if ages_s else 0
        ancien_avg = round(sum(ancien_s) / len(ancien_s), 1) if ancien_s else 0
        sal_avg = round(sum(sal_s) / len(sal_s), 2) if sal_s else 0
        service_stats.append({
            'service': service_name,
            'count': count,
            'age_avg': age_avg,
            'ancien_avg': ancien_avg,
            'sal_avg': sal_avg
        })

    # Gender distribution counts
    sexe_counts = db.session.query(Agent.sexe, db.func.count(Agent.id)).group_by(Agent.sexe).all()
    sexe_labels = [s if s else 'Non spécifié' for s, _ in sexe_counts]
    sexe_values = [c for _, c in sexe_counts]

    # Contract type distribution counts
    contract_counts = db.session.query(Agent.type_contrat, db.func.count(Agent.id)).group_by(Agent.type_contrat).all()
    contract_stats = [(ctype if ctype else 'Non spécifié', count) for ctype, count in contract_counts]

    # Status distribution counts
    statut_counts = db.session.query(Agent.statut, db.func.count(Agent.id)).group_by(Agent.statut).all()
    status_stats = [(statut if statut else 'Non spécifié', count) for statut, count in statut_counts]

    # Leave consumption by type: sum of days
    leave_type_counts = {}
    for conge in Conge.query.all():
        t = conge.type_conge
        days = (conge.date_fin - conge.date_debut).days + 1
        leave_type_counts[t] = leave_type_counts.get(t, 0) + days
    leave_stats = list(leave_type_counts.items())

    # Generate charts as images for offline use
    import os
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    img_dir = os.path.join(app.root_path, 'static', 'img')
    os.makedirs(img_dir, exist_ok=True)
    # Gender chart (pie)
    if sexe_values:
        plt.figure(figsize=(4, 4), dpi=100)
        plt.pie(sexe_values, labels=sexe_labels, autopct='%1.1f%%', startangle=90)
        plt.title('Répartition par sexe')
        plt.tight_layout()
        gender_path = os.path.join(img_dir, 'gender_chart.png')
        plt.savefig(gender_path, transparent=True)
        plt.close()
    # Service count chart
    if service_stats:
        plt.figure(figsize=(4, 4), dpi=100)
        names = [s['service'] for s in service_stats]
        counts = [s['count'] for s in service_stats]
        plt.bar(names, counts, color='#3498db')
        plt.title('Effectifs par service')
        plt.xticks(rotation=45, ha='right')
        plt.ylabel('Nombre d\'agents')
        plt.tight_layout()
        service_chart_path = os.path.join(img_dir, 'service_chart.png')
        plt.savefig(service_chart_path, transparent=True)
        plt.close()
    # Contract type chart
    if contract_stats:
        plt.figure(figsize=(4, 4), dpi=100)
        c_labels = [c for c, _ in contract_stats]
        c_values = [count for _, count in contract_stats]
        plt.bar(c_labels, c_values, color='#95a5a6')
        plt.title('Répartition par type de contrat')
        plt.xticks(rotation=45, ha='right')
        plt.ylabel('Nombre d\'agents')
        plt.tight_layout()
        contract_chart_path = os.path.join(img_dir, 'contract_chart.png')
        plt.savefig(contract_chart_path, transparent=True)
        plt.close()
    # Leave consumption chart
    if leave_stats:
        plt.figure(figsize=(4, 4), dpi=100)
        l_labels = [t for t, _ in leave_stats]
        l_values = [val for _, val in leave_stats]
        plt.bar(l_labels, l_values, color='#e67e22')
        plt.title('Consommation de congés par type')
        plt.xticks(rotation=45, ha='right')
        plt.ylabel('Total de jours')
        plt.tight_layout()
        leave_type_chart_path = os.path.join(img_dir, 'leave_type_chart.png')
        plt.savefig(leave_type_chart_path, transparent=True)
        plt.close()

    # Timestamp for cache busting
    from time import time
    timestamp = int(time())
    return render_template(
        'dashboard.html',
        total_agents=total_agents,
        age_moyen=age_moyen,
        anciennete_moyenne=anciennete_moyenne,
        salaire_moyen=salaire_moyen,
        service_stats=service_stats,
        gender_stats=sexe_counts,
        contract_stats=contract_stats,
        status_stats=status_stats,
        leave_stats=leave_stats,
        timestamp=timestamp
    )


@app.route('/agents', methods=['GET', 'POST'])
def agents_page():
    """List, create and manage agents."""
    if request.method == 'POST':
        # Handle form submission for new agent
        form = request.form
        try:
            agent = Agent(
                matricule=form['matricule'],
                nom=form['nom'],
                prenom=form['prenom'],
                date_naissance=date.fromisoformat(form['date_naissance']),
                sexe=form.get('sexe'),
                adresse=form.get('adresse'),
                telephone=form.get('telephone'),
                email=form.get('email'),
                situation_matrimoniale=form.get('situation_matrimoniale'),
                nombre_enfants=int(form.get('nombre_enfants') or 0),
                nationalite=form.get('nationalite'),
                date_embauche=date.fromisoformat(form['date_embauche']),
                poste_actuel=form.get('poste_actuel'),
                service=form.get('service'),
                fonction=form.get('fonction'),
                type_contrat=form.get('type_contrat'),
                statut=form.get('statut'),
                salaire_base=float(form.get('salaire_base') or 0),
                primes=float(form.get('primes') or 0),
                indemnites=float(form.get('indemnites') or 0),
                date_fin_contrat=date.fromisoformat(form['date_fin_contrat']) if form.get('date_fin_contrat') else None,
                solde_conges=float(form.get('solde_conges') or 0)
            )
            db.session.add(agent)
            db.session.commit()
            flash("Nouvel agent créé avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de l'ajout de l'agent: {e}", "danger")
        return redirect(url_for('agents_page'))

    # Handle search and filtering on GET
    if request.method == 'GET':
        search_query = request.args.get('search', '').strip()
        service_filter = request.args.get('service_filter', '').strip()
        statut_filter = request.args.get('statut_filter', '').strip()
        # Build base query
        query = Agent.query
        if search_query:
            like_term = f"%{search_query}%"
            query = query.filter(
                db.or_(
                    Agent.nom.ilike(like_term),
                    Agent.prenom.ilike(like_term),
                    Agent.matricule.ilike(like_term)
                )
            )
        if service_filter:
            query = query.filter_by(service=service_filter)
        if statut_filter:
            query = query.filter_by(statut=statut_filter)
        # Pagination on filtered query
        page = request.args.get('page', 1, type=int)
        per_page = 10
        pagination = query.order_by(Agent.nom).paginate(page=page, per_page=per_page, error_out=False)
        agents_list = pagination.items
        total_pages = pagination.pages
        start = max(1, page - 2)
        end = min(total_pages, page + 2)
        page_numbers = list(range(start, end + 1))
        # Unique status list for filter
        statuses = [row[0] for row in db.session.query(Agent.statut).distinct().all() if row[0]]
        from datetime import datetime as _dt
        return render_template(
            'agents.html',
            agents=agents_list,
            pagination=pagination,
            page_numbers=page_numbers,
            current_page=page,
            total_pages=total_pages,
            datetime=_dt,
            situations=SITUATIONS,
            services=SERVICES,
            search_query=search_query,
            service_filter=service_filter,
            statut_filter=statut_filter,
            status_list=statuses
        )


@app.route('/conges', methods=['GET', 'POST'])
def conges_page():
    """List, create and manage leave requests with search and filters."""
    # Handle creation of a new leave request
    if request.method == 'POST':
        form = request.form
        try:
            conge = Conge(
                agent_id=int(form['agent_id']),
                type_conge=form['type_conge'],
                date_debut=date.fromisoformat(form['date_debut']),
                date_fin=date.fromisoformat(form['date_fin']),
                etat=form.get('etat') or 'En cours'
            )
            db.session.add(conge)
            db.session.commit()
            flash("Congé créé avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de l'ajout du congé: {e}", "danger")
        return redirect(url_for('conges_page'))

    # Handle search and filtering on GET
    search_query = request.args.get('search', '').strip()
    type_filter = request.args.get('type_filter', '').strip()
    etat_filter = request.args.get('etat_filter', '').strip()
    # Build base query and join with Agent for searching by agent fields
    query = Conge.query.join(Agent)
    if search_query:
        like_term = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Agent.nom.ilike(like_term),
                Agent.prenom.ilike(like_term),
                Agent.matricule.ilike(like_term)
            )
        )
    if type_filter:
        query = query.filter_by(type_conge=type_filter)
    if etat_filter:
        query = query.filter_by(etat=etat_filter)
    # Pagination on filtered query
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = query.order_by(Conge.date_debut.desc()).paginate(page=page, per_page=per_page, error_out=False)
    conges_list = pagination.items
    total_pages = pagination.pages
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    page_numbers = list(range(start, end + 1))
    # Dropdown lists for type and etat filters
    type_list = [row[0] for row in db.session.query(Conge.type_conge).distinct().all() if row[0]]
    etat_list = [row[0] for row in db.session.query(Conge.etat).distinct().all() if row[0]]
    agents = Agent.query.all()
    return render_template(
        'conges.html',
        conges=conges_list,
        agents=agents,
        pagination=pagination,
        page_numbers=page_numbers,
        current_page=page,
        total_pages=total_pages,
        search_query=search_query,
        type_filter=type_filter,
        etat_filter=etat_filter,
        type_list=type_list,
        etat_list=etat_list
    )


@app.route('/evolution', methods=['GET', 'POST'])
def evolution_page():
    """List, create and manage HR events with search and filters."""
    # Handle creation of a new event
    if request.method == 'POST':
        form = request.form
        try:
            event = EvenementRH(
                agent_id=int(form['agent_id']),
                date_evenement=date.fromisoformat(form['date_evenement']),
                type_evenement=form['type_evenement'],
                description=form.get('description')
            )
            db.session.add(event)
            db.session.commit()
            flash("Événement RH ajouté avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de l'ajout de l'événement RH: {e}", "danger")
        return redirect(url_for('evolution_page'))

    # Handle search and filtering on GET
    search_query = request.args.get('search', '').strip()
    type_filter = request.args.get('type_filter', '').strip()
    # Build base query and join with Agent for searching by agent fields
    query = EvenementRH.query.join(Agent)
    if search_query:
        like_term = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Agent.nom.ilike(like_term),
                Agent.prenom.ilike(like_term),
                Agent.matricule.ilike(like_term)
            )
        )
    if type_filter:
        query = query.filter_by(type_evenement=type_filter)
    # Pagination on filtered query
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = query.order_by(EvenementRH.date_evenement.desc()).paginate(page=page, per_page=per_page, error_out=False)
    events_list = pagination.items
    total_pages = pagination.pages
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    page_numbers = list(range(start, end + 1))
    # Dropdown list for event types
    event_types = [row[0] for row in db.session.query(EvenementRH.type_evenement).distinct().all() if row[0]]
    agents = Agent.query.all()
    return render_template(
        'evolution.html',
        events=events_list,
        agents=agents,
        pagination=pagination,
        page_numbers=page_numbers,
        current_page=page,
        total_pages=total_pages,
        search_query=search_query,
        type_filter=type_filter,
        event_types=event_types
    )


# ---------------------------------------------------------------------------
# AJAX/partial routes for live search and pagination
# These routes return only the table markup and pagination controls. They are
# consumed by fetch() calls in the front-end to update the tables without
# reloading the whole page. See templates/partials/*.html for markup.

from datetime import datetime  # for passing to Jinja templates

@app.route('/agents/partial')
def agents_partial():
    """Return a partial HTML fragment for the agents table based on search and filters."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search_query = request.args.get('search', '').strip()
    service_filter = request.args.get('service_filter', '').strip()
    statut_filter = request.args.get('statut_filter', '').strip()
    query = Agent.query
    if search_query:
        like = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Agent.nom.ilike(like),
                Agent.prenom.ilike(like),
                Agent.matricule.ilike(like)
            )
        )
    if service_filter:
        query = query.filter(Agent.service == service_filter)
    if statut_filter:
        query = query.filter(Agent.statut == statut_filter)
    pagination = query.order_by(Agent.nom).paginate(page=page, per_page=per_page, error_out=False)
    total_pages = pagination.pages or 1
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    page_numbers = list(range(start, end + 1))
    return render_template(
        'partials/agents_table.html',
        agents=pagination.items,
        pagination=pagination,
        page_numbers=page_numbers,
        total_pages=total_pages,
        search_query=search_query,
        service_filter=service_filter,
        statut_filter=statut_filter,
        datetime=datetime
    )


@app.route('/conges/partial')
def conges_partial():
    """Return a partial HTML fragment for the leave requests table based on search and filters."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search_query = request.args.get('search', '').strip()
    type_filter = request.args.get('type_filter', '').strip()
    etat_filter = request.args.get('etat_filter', '').strip()
    # Build query joining Agent for search
    query = Conge.query.join(Agent)
    if search_query:
        like = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Agent.nom.ilike(like),
                Agent.prenom.ilike(like),
                Agent.matricule.ilike(like)
            )
        )
    if type_filter:
        query = query.filter(Conge.type_conge == type_filter)
    if etat_filter:
        query = query.filter(Conge.etat == etat_filter)
    pagination = query.order_by(Conge.date_debut.desc()).paginate(page=page, per_page=per_page, error_out=False)
    total_pages = pagination.pages or 1
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    page_numbers = list(range(start, end + 1))
    return render_template(
        'partials/conges_table.html',
        conges=pagination.items,
        pagination=pagination,
        page_numbers=page_numbers,
        total_pages=total_pages,
        search_query=search_query,
        type_filter=type_filter,
        etat_filter=etat_filter
    )


@app.route('/evolution/partial')
def evolution_partial():
    """Return a partial HTML fragment for the HR events table based on search and filters."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    search_query = request.args.get('search', '').strip()
    type_filter = request.args.get('type_filter', '').strip()
    query = EvenementRH.query.join(Agent)
    if search_query:
        like = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Agent.nom.ilike(like),
                Agent.prenom.ilike(like),
                Agent.matricule.ilike(like)
            )
        )
    if type_filter:
        query = query.filter(EvenementRH.type_evenement == type_filter)
    pagination = query.order_by(EvenementRH.date_evenement.desc()).paginate(page=page, per_page=per_page, error_out=False)
    total_pages = pagination.pages or 1
    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    page_numbers = list(range(start, end + 1))
    return render_template(
        'partials/evolution_table.html',
        events=pagination.items,
        pagination=pagination,
        page_numbers=page_numbers,
        total_pages=total_pages,
        search_query=search_query,
        type_filter=type_filter
    )


@app.route('/delete_agent/<int:agent_id>', methods=['POST'])
def delete_agent(agent_id):
    """Delete an agent and related records."""
    agent = Agent.query.get_or_404(agent_id)
    try:
        # Delete related leaves and events
        Conge.query.filter_by(agent_id=agent_id).delete()
        EvenementRH.query.filter_by(agent_id=agent_id).delete()
        db.session.delete(agent)
        db.session.commit()
        flash("Agent supprimé.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Erreur lors de la suppression: {e}", "danger")
    return redirect(url_for('agents_page'))


@app.route('/delete_conge/<int:conge_id>', methods=['POST'])
def delete_conge(conge_id):
    """Delete a leave request."""
    conge = Conge.query.get_or_404(conge_id)
    try:
        db.session.delete(conge)
        db.session.commit()
        flash("Congé supprimé.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Erreur lors de la suppression: {e}", "danger")
    return redirect(url_for('conges_page'))


@app.route('/delete_event/<int:event_id>', methods=['POST'])
def delete_event(event_id):
    """Delete an HR event."""
    event = EvenementRH.query.get_or_404(event_id)
    try:
        db.session.delete(event)
        db.session.commit()
        flash("Événement supprimé.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Erreur lors de la suppression: {e}", "danger")
    return redirect(url_for('evolution_page'))


# Detail page for an agent
@app.route('/agent/<int:agent_id>')
def agent_detail(agent_id):
    agent = Agent.query.get_or_404(agent_id)
    return render_template('agent_detail.html', agent=agent)


# Edit an agent
@app.route('/edit_agent/<int:agent_id>', methods=['GET', 'POST'])
def edit_agent(agent_id):
    agent = Agent.query.get_or_404(agent_id)
    if request.method == 'POST':
        form = request.form
        try:
            agent.matricule = form['matricule']
            agent.nom = form['nom']
            agent.prenom = form['prenom']
            agent.date_naissance = date.fromisoformat(form['date_naissance'])
            agent.sexe = form.get('sexe')
            agent.adresse = form.get('adresse')
            agent.telephone = form.get('telephone')
            agent.email = form.get('email')
            agent.situation_matrimoniale = form.get('situation_matrimoniale')
            agent.nombre_enfants = int(form.get('nombre_enfants') or 0)
            agent.nationalite = form.get('nationalite')
            agent.date_embauche = date.fromisoformat(form['date_embauche'])
            agent.poste_actuel = form.get('poste_actuel')
            agent.service = form.get('service')
            agent.fonction = form.get('fonction')
            agent.type_contrat = form.get('type_contrat')
            agent.statut = form.get('statut')
            agent.salaire_base = float(form.get('salaire_base') or 0)
            agent.primes = float(form.get('primes') or 0)
            agent.indemnites = float(form.get('indemnites') or 0)
            agent.date_fin_contrat = date.fromisoformat(form['date_fin_contrat']) if form.get('date_fin_contrat') else None
            agent.solde_conges = float(form.get('solde_conges') or 0)
            db.session.commit()
            flash("Agent modifié avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de la modification: {e}", "danger")
        return redirect(url_for('agents_page'))
    return render_template('edit_agent.html', agent=agent, situations=SITUATIONS, services=SERVICES)


# Edit a leave (congé)
@app.route('/edit_conge/<int:conge_id>', methods=['GET', 'POST'])
def edit_conge(conge_id):
    conge = Conge.query.get_or_404(conge_id)
    agents = Agent.query.all()
    if request.method == 'POST':
        form = request.form
        try:
            conge.agent_id = int(form['agent_id'])
            conge.type_conge = form['type_conge']
            conge.date_debut = date.fromisoformat(form['date_debut'])
            conge.date_fin = date.fromisoformat(form['date_fin'])
            conge.etat = form.get('etat') or 'En cours'
            db.session.commit()
            flash("Congé modifié avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de la modification du congé: {e}", "danger")
        return redirect(url_for('conges_page'))
    return render_template('edit_conge.html', conge=conge, agents=agents)


# Edit an HR event
@app.route('/edit_event/<int:event_id>', methods=['GET', 'POST'])
def edit_event(event_id):
    event = EvenementRH.query.get_or_404(event_id)
    agents = Agent.query.all()
    if request.method == 'POST':
        form = request.form
        try:
            event.agent_id = int(form['agent_id'])
            event.date_evenement = date.fromisoformat(form['date_evenement'])
            event.type_evenement = form['type_evenement']
            event.description = form.get('description')
            db.session.commit()
            flash("Événement modifié avec succès.", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors de la modification de l'événement: {e}", "danger")
        return redirect(url_for('evolution_page'))
    return render_template('edit_event.html', event=event, agents=agents)


if __name__ == '__main__':
    # Create database tables if they don't exist
    with app.app_context():
        db.create_all()
    app.run(debug=True)