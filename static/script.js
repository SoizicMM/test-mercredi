// Définition d'une classe Diaporama pour organiser le code proprement 
class Diaporama {
    constructor(classeCSS) {
        this.images = document.querySelectorAll(`.${classeCSS} img`); //Sélectionne toutes les images
        this.indexActuel = 0; // On commence avec l'image 1 
        this.demarrer();   /// Lancer automatiquement la fonction démarrer
    }

changerImage() {
    // Supprimer la classe "active" de l'image actuelle
    this.images[this.indexActuel].classList.remove('active');

    // Passe à l'image suivante , en boucle 
    this.indexActuel = (this.indexActuel + 1) % this.images.length;

    // Ajouter "active" sur la nouvelle image
    this.images[this.indexActuel].classList.add('active');
}

demarrer() {
    // Toutes les 3 secondes, on appelle la méthode changerImage()
    setInterval(() => this.changerImage(), 3000);
}

}

// Création d'une instance du diaporama 
const monDiapo = new Diaporama("diaporama");


